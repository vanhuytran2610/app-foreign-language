"""Sinh bài học bằng Grok, theo từng bài một (mỗi việc nền < 300 s trên Vercel).

Luồng: plan (dàn ý N bài) → N việc `generate-lesson` → mỗi bài: sinh → sửa lỗi cấu trúc (1 lần)
→ validator lớp 2 → Grok tự review lớp 3 → lưu ở trạng thái `review` chờ admin duyệt.
"""

import logging

from pydantic import ValidationError
from sqlalchemy import func, select, update

from app.ai import prompts
from app.ai.xai import AIUnavailable, get_ai
from app.content.schemas import LessonContent
from app.config import get_settings
from app.db import session_maker
from app.models import AiJob, AiUsage, ContentFlag, Course, Lesson, Level
from app.services import queue
from app.services.flags import revalidate

log = logging.getLogger(__name__)


async def _finish_one(db, job_id: int, ok: bool, flags: int = 0) -> None:
    col = AiJob.done if ok else AiJob.failed
    row = (
        await db.execute(
            update(AiJob)
            .where(AiJob.id == job_id)
            .values({col.key: col + 1, "flag_count": AiJob.flag_count + flags, "stage": "Đang soạn bài"})
            .returning(AiJob.done, AiJob.failed, AiJob.total)
        )
    ).one()
    if row.done + row.failed >= row.total:
        await db.execute(
            update(AiJob).where(AiJob.id == job_id).values(status="done" if row.done else "failed", stage="Hoàn tất — chờ duyệt" if row.done else "Thất bại")
        )
    await db.commit()


@queue.handler("plan-level")
async def plan_level(body: dict) -> None:
    job_id = body["job_id"]
    async with session_maker()() as db:
        job = await db.get(AiJob, job_id)
        p = job.params
        level = await db.get(Level, p["level_id"])
        course = await db.get(Course, level.course_id)
        existing = (await db.execute(select(Lesson.title).where(Lesson.level_id == level.id).order_by(Lesson.position))).scalars().all()
        job.status, job.stage = "running", "Lập dàn ý"
        await db.commit()
        try:
            ai = get_ai()
            data, tokens = await ai.chat_json(
                prompts.SYSTEM_LESSON,
                prompts.outline_prompt(course.language.name, course.domain.name, level.position, level.goal, p["count"], list(existing), p.get("hint", "")),
            )
            db.add(AiUsage(user_id=job.created_by, provider="xai", feature="outline", units=tokens, unit="tokens"))
            items = [x for x in data.get("lessons", []) if isinstance(x, dict) and x.get("title")][: p["count"]]
            if not items:
                raise AIUnavailable("AI không trả về dàn ý")
        except AIUnavailable as e:
            job.status, job.stage, job.error = "failed", "Thất bại", str(e)
            await db.commit()
            return
        start = (await db.execute(select(func.coalesce(func.max(Lesson.position), 0)).where(Lesson.level_id == level.id))).scalar_one()
        job.total, job.stage = len(items), "Đang soạn bài"
        job.result = {"outline": items}
        await db.commit()
    for i, item in enumerate(items):
        await queue.enqueue("generate-lesson", {"job_id": job_id, "position": start + 1 + i, **{k: str(item.get(k, "")) for k in ("title", "objectives_vi", "situation")}})


@queue.handler("generate-lesson")
async def generate_lesson(body: dict) -> None:
    job_id = body["job_id"]
    async with session_maker()() as db:
        job = await db.get(AiJob, job_id)
        level = await db.get(Level, job.params["level_id"])
        course = await db.get(Course, level.course_id)
        lang = course.language
        dup = (await db.execute(select(Lesson.id).where(Lesson.level_id == level.id, Lesson.position == body["position"]))).scalar_one_or_none()
        if dup:  # QStash có thể gửi lại cùng một việc
            return
        ai = get_ai()
        tokens = 0
        try:
            user_msg = prompts.lesson_prompt(lang.name, lang.code, course.domain.name, level.position, body["title"], body["objectives_vi"], body["situation"])
            data, t = await ai.chat_json(prompts.SYSTEM_LESSON, user_msg, temperature=0.6)
            tokens += t
            try:
                content = LessonContent.model_validate(data).model_dump(exclude_none=True)
            except ValidationError as e:
                errs = [f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()]
                data, t = await ai.chat_json(prompts.SYSTEM_LESSON, user_msg + "\n\n" + prompts.fix_prompt(errs), temperature=0.2)
                tokens += t
                content = LessonContent.model_validate(data).model_dump(exclude_none=True)
        except (AIUnavailable, ValidationError) as e:
            log.warning("Sinh bài lỗi (job %s): %s", job_id, e)
            job.result = {**job.result, "errors": [*job.result.get("errors", []), f"{body['title']}: {str(e)[:200]}"]}
            await db.commit()
            await _finish_one(db, job_id, ok=False)
            return

        lesson = Lesson(
            level_id=level.id, position=body["position"], title=body["title"][:160], objectives_vi=body["objectives_vi"],
            status="review", content=content, created_by_ai=True, est_minutes=max(8, len(content["steps"])),
        )
        db.add(lesson)
        await db.flush()
        flags = await revalidate(db, lesson, lang.code, level.position)
        n_flags = len(flags)
        try:
            review, t = await ai.chat_json(prompts.SYSTEM_REVIEW, prompts.review_prompt(lang.name, level.position, content), model=get_settings().review_model)
            tokens += t
            for it in (review.get("issues") or [])[:20]:
                if not isinstance(it, dict) or not it.get("message"):
                    continue
                sev = "error" if it.get("severity") == "error" else "warn"
                db.add(ContentFlag(lesson_id=lesson.id, step_id=str(it.get("step_id") or "")[:40] or None, source="ai_review", rule="ai_review", severity=sev, message=str(it["message"])[:500], detail={"suggestion": it.get("suggestion", "")}))
                n_flags += 1
        except AIUnavailable as e:
            log.warning("AI review lỗi: %s", e)
        db.add(AiUsage(user_id=job.created_by, provider="xai", feature="generate_lesson", units=tokens, unit="tokens"))
        await db.commit()
        await _finish_one(db, job_id, ok=True, flags=n_flags)
