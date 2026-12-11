from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.ai.xai import AIUnavailable, get_ai
from app.config import get_settings
from app.content.grading import grade_step
from app.content.schemas import find_step, skill_of
from app.models import Attempt, Course, Enrollment, Language, Lesson, LessonProgress, LessonResource, Level
from app.routers.common import lang_out, load_lesson
from app.security import SessionDep, UserDep
from app.services import media, stats

router = APIRouter(tags=["learn"])


@router.get("/languages")
async def languages(db: SessionDep):
    rows = (await db.execute(select(Language).where(Language.active).order_by(Language.id))).scalars().all()
    return [lang_out(x) for x in rows]


async def _course_progress(db, user_id: int) -> dict[int, dict]:
    """{course_id: {total, completed}} — đếm bài đã xuất bản và bài user đã hoàn thành."""
    total = dict(
        (await db.execute(
            select(Level.course_id, func.count(Lesson.id)).join(Lesson, Lesson.level_id == Level.id).where(Lesson.status == "published").group_by(Level.course_id)
        )).all()
    )
    done = dict(
        (await db.execute(
            select(Level.course_id, func.count(LessonProgress.lesson_id))
            .join(Lesson, Lesson.id == LessonProgress.lesson_id)
            .join(Level, Level.id == Lesson.level_id)
            .where(LessonProgress.user_id == user_id, LessonProgress.status == "completed", Lesson.status == "published")
            .group_by(Level.course_id)
        )).all()
    )
    return {cid: {"total": total.get(cid, 0), "completed": done.get(cid, 0)} for cid in set(total) | set(done)}


@router.get("/courses")
async def courses(user: UserDep, db: SessionDep, lang: str | None = None):
    q = select(Course).where(Course.status == "published").order_by(Course.language_id, Course.domain_id)
    rows = (await db.execute(q)).scalars().all()
    prog = await _course_progress(db, user.id)
    enrolled = {
        e.course_id: e for e in (await db.execute(select(Enrollment).where(Enrollment.user_id == user.id))).scalars().all()
    }
    out = []
    for c in rows:
        if lang and c.language.code != lang:
            continue
        p = prog.get(c.id, {"total": 0, "completed": 0})
        e = enrolled.get(c.id)
        out.append({
            "id": c.id, "slug": c.slug, "title": c.title, "description": c.description,
            "language": lang_out(c.language), "domain": {"code": c.domain.code, "name": c.domain.name},
            "lessons_total": p["total"], "lessons_completed": p["completed"],
            "enrolled": e is not None, "current_lesson_id": e.current_lesson_id if e else None,
            "last_seen_at": e.last_seen_at if e else None,
        })
    return out


@router.get("/courses/{slug}")
async def course_detail(slug: str, user: UserDep, db: SessionDep):
    c = (await db.execute(select(Course).where(Course.slug == slug, Course.status == "published"))).scalar_one_or_none()
    if not c:
        raise HTTPException(404, "Không tìm thấy khóa học")
    levels = (await db.execute(select(Level).where(Level.course_id == c.id).order_by(Level.position))).scalars().all()
    lessons = (
        await db.execute(
            select(Lesson.id, Lesson.level_id, Lesson.position, Lesson.title, Lesson.objectives_vi, Lesson.est_minutes)
            .join(Level, Level.id == Lesson.level_id)
            .where(Level.course_id == c.id, Lesson.status == "published")
            .order_by(Level.position, Lesson.position)
        )
    ).all()
    progress = {
        p.lesson_id: p for p in (await db.execute(
            select(LessonProgress).where(LessonProgress.user_id == user.id, LessonProgress.lesson_id.in_([x.id for x in lessons] or [0]))
        )).scalars().all()
    }
    e = await db.get(Enrollment, (user.id, c.id))
    next_id = None
    for x in lessons:
        if not (progress.get(x.id) and progress[x.id].status == "completed"):
            next_id = x.id
            break
    out_levels = []
    for lv in levels:
        ls = [x for x in lessons if x.level_id == lv.id]
        out_levels.append({
            "id": lv.id, "position": lv.position, "name": lv.name, "goal": lv.goal,
            "lessons": [{
                "id": x.id, "position": x.position, "title": x.title, "objectives_vi": x.objectives_vi, "est_minutes": x.est_minutes,
                "status": progress[x.id].status if x.id in progress else "new",
                "best_score": progress[x.id].best_score if x.id in progress else None,
            } for x in ls],
        })
    return {
        "id": c.id, "slug": c.slug, "title": c.title, "description": c.description,
        "language": lang_out(c.language), "domain": {"code": c.domain.code, "name": c.domain.name},
        "levels": out_levels, "next_lesson_id": (e.current_lesson_id if e and e.current_lesson_id else None) or next_id,
    }


@router.get("/lessons/{lesson_id}")
async def lesson_detail(lesson_id: int, user: UserDep, db: SessionDep):
    lesson, level, course = await load_lesson(db, lesson_id, user)
    resources = (
        await db.execute(select(LessonResource).where(LessonResource.lesson_id == lesson.id, LessonResource.status == "approved").order_by(LessonResource.id))
    ).scalars().all()
    nxt = (
        await db.execute(
            select(Lesson.id).join(Level, Level.id == Lesson.level_id)
            .where(Level.course_id == course.id, Lesson.status == "published",
                   (Level.position > level.position) | ((Level.position == level.position) & (Lesson.position > lesson.position)))
            .order_by(Level.position, Lesson.position).limit(1)
        )
    ).scalar_one_or_none()
    if lesson.status == "published" and course.status == "published":
        stmt = insert(Enrollment).values(user_id=user.id, course_id=course.id, current_lesson_id=lesson.id)
        stmt = stmt.on_conflict_do_update(index_elements=["user_id", "course_id"], set_={"current_lesson_id": lesson.id, "last_seen_at": func.now()})
        await db.execute(stmt)
        await db.commit()
    return {
        "id": lesson.id, "title": lesson.title, "objectives_vi": lesson.objectives_vi, "est_minutes": lesson.est_minutes,
        "status": lesson.status, "version": lesson.version, "content": lesson.content,
        "course": {"id": course.id, "slug": course.slug, "title": course.title}, "level": {"position": level.position, "name": level.name},
        "language": lang_out(course.language), "tts_enabled": get_ai().enabled, "next_lesson_id": nxt,
        "resources": [{
            "id": r.id, "kind": r.kind, "url": r.url, "title": r.title, "source_domain": r.source_domain, "video_id": r.video_id,
            "start_s": r.start_s, "end_s": r.end_s, "summary_vi": r.summary_vi, "excerpt": r.excerpt, "vocab_hits": r.vocab_hits,
        } for r in resources],
    }


class AttemptIn(BaseModel):
    step_id: str = Field(max_length=40)
    answer: Any = None
    duration_ms: int = Field(default=0, ge=0, le=3_600_000)


@router.post("/lessons/{lesson_id}/attempts")
async def submit_attempt(lesson_id: int, body: AttemptIn, user: UserDep, db: SessionDep):
    lesson, _, _ = await load_lesson(db, lesson_id, user)
    step = find_step(lesson.content, body.step_id)
    if not step:
        raise HTTPException(404, "Không tìm thấy bước này trong bài")
    if step["type"] in ("pron_word", "pron_sentence"):
        raise HTTPException(400, "Bước phát âm được chấm qua /speech/assess")
    g = grade_step(step, body.answer)
    skill = skill_of(step["type"])
    db.add(Attempt(user_id=user.id, lesson_id=lesson.id, step_id=body.step_id, type=step["type"], skill=skill,
                   answer=body.answer, is_correct=g.is_correct, score=g.score, duration_ms=body.duration_ms))
    await stats.bump(db, user.id, skill, is_correct=g.is_correct, score=g.score, seconds=body.duration_ms // 1000,
                     new_items=1 if step["type"] == "vocab_card" else 0)
    await db.commit()
    return {"is_correct": g.is_correct, "score": g.score, "expected": g.expected}


class CompleteIn(BaseModel):
    score: float = Field(ge=0, le=1)


@router.post("/lessons/{lesson_id}/complete")
async def complete_lesson(lesson_id: int, body: CompleteIn, user: UserDep, db: SessionDep):
    lesson, _, _ = await load_lesson(db, lesson_id, user)
    now = datetime.now(UTC)
    stmt = insert(LessonProgress).values(user_id=user.id, lesson_id=lesson.id, status="completed", best_score=body.score, completed_at=now, updated_at=now)
    stmt = stmt.on_conflict_do_update(
        index_elements=["user_id", "lesson_id"],
        set_={"status": "completed", "best_score": func.greatest(LessonProgress.best_score, body.score), "completed_at": func.coalesce(LessonProgress.completed_at, now), "updated_at": now},
    )
    await db.execute(stmt)
    await db.commit()
    return {"ok": True}


@router.get("/lessons/{lesson_id}/tts")
async def lesson_tts(lesson_id: int, text: str, user: UserDep, db: SessionDep):
    """Audio mẫu cho một câu trong bài. Chỉ chấp nhận câu có trong bài (chống lạm dụng TTS tốn phí)."""
    lesson, _, course = await load_lesson(db, lesson_id, user)
    text = text.strip()
    if not text or len(text) > 300 or text not in _texts(lesson.content):
        raise HTTPException(400, "Câu này không thuộc bài học")
    ai = get_ai()
    if not ai.enabled:
        raise HTTPException(404, "Chưa bật TTS — trình duyệt sẽ tự đọc")
    try:
        url = await media.tts_url(db, ai, course.language.code, text, user.id)
    except AIUnavailable as e:
        raise HTTPException(503, str(e)) from e
    return RedirectResponse(url, status_code=302)


def _texts(content: dict) -> set[str]:
    out: set[str] = set()

    def walk(v):
        if isinstance(v, str):
            out.add(v.strip())
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)

    walk(content)
    return out


@router.get("/media/tts/{name}")
async def local_media(name: str):
    """Chỉ dùng ở dev (STORAGE_BACKEND=local). Production phát từ R2/CDN."""
    if not name.endswith(".mp3") or not name[:-4].isalnum():
        raise HTTPException(404)
    path = Path(get_settings().media_dir) / "tts" / name
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, media_type="audio/mpeg", headers={"Cache-Control": "public, max-age=31536000, immutable"})
