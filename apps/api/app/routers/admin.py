import re
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from app.ai import prompts
from app.ai.xai import AIUnavailable, get_ai
from app.content.grading import normalize
from app.content.schemas import LessonContent
from app.content.validation import validate_lesson
from app.models import (
    AiJob, AiUsage, ContentFlag, Course, Enrollment, Feedback, Language, Lesson, LessonResource, Level, LevelWord, SourceAllowlist,
    User, UserDailyStats,
)
from app.routers.common import lang_out, load_lesson
from app.routers.me import course_progress_for, feedback_out, weak_points
from app.security import AdminDep, SessionDep, revoke_all
from app.services import queue, stats
from app.services.flags import open_errors, revalidate, wordlist_for
from app.services.stats import today_local

router = APIRouter(prefix="/admin", tags=["admin"])


# ---------------- Tổng quan ----------------
@router.get("/overview")
async def overview(_: AdminDep, db: SessionDep):
    count = lambda q: db.execute(q)  # noqa: E731
    users = (await count(select(func.count()).select_from(User).where(User.role == "user"))).scalar_one()
    published = (await count(select(func.count()).select_from(Lesson).where(Lesson.status == "published"))).scalar_one()
    review = (await count(select(func.count()).select_from(Lesson).where(Lesson.status == "review"))).scalar_one()
    flags = (await count(select(func.count()).select_from(ContentFlag).where(ContentFlag.status == "open"))).scalar_one()
    fb = (await count(select(func.count()).select_from(Feedback).where(Feedback.read_at.is_(None)))).scalar_one()
    return {"learners": users, "lessons_published": published, "lessons_in_review": review, "open_flags": flags, "new_feedback": fb,
            "platform": await stats.platform_summary(db)}


# ---------------- Khóa học & bài học ----------------
@router.get("/courses")
async def list_courses(_: AdminDep, db: SessionDep):
    courses = (await db.execute(select(Course).order_by(Course.language_id, Course.domain_id))).scalars().all()
    by_status = (await db.execute(
        select(Level.course_id, Lesson.status, func.count()).join(Lesson, Lesson.level_id == Level.id).group_by(Level.course_id, Lesson.status)
    )).all()
    flags = dict((await db.execute(
        select(Level.course_id, func.count()).select_from(ContentFlag).join(Lesson, Lesson.id == ContentFlag.lesson_id)
        .join(Level, Level.id == Lesson.level_id).where(ContentFlag.status == "open").group_by(Level.course_id)
    )).all())
    learners = dict((await db.execute(select(Enrollment.course_id, func.count()).group_by(Enrollment.course_id))).all())
    out = []
    for c in courses:
        counts = {s: n for cid, s, n in by_status if cid == c.id}
        out.append({"id": c.id, "slug": c.slug, "title": c.title, "status": c.status, "language": lang_out(c.language),
                    "domain": {"code": c.domain.code, "name": c.domain.name}, "lessons": counts, "open_flags": flags.get(c.id, 0),
                    "learners": learners.get(c.id, 0)})
    return out


@router.get("/courses/{course_id}")
async def course_detail(course_id: int, _: AdminDep, db: SessionDep):
    c = await db.get(Course, course_id)
    if not c:
        raise HTTPException(404, "Không tìm thấy khóa học")
    levels = (await db.execute(select(Level).where(Level.course_id == c.id).order_by(Level.position))).scalars().all()
    lessons = (await db.execute(select(Lesson).join(Level).where(Level.course_id == c.id).order_by(Lesson.position))).scalars().all()
    flags = dict((await db.execute(
        select(ContentFlag.lesson_id, func.count()).where(ContentFlag.status == "open", ContentFlag.lesson_id.in_([x.id for x in lessons] or [0])).group_by(ContentFlag.lesson_id)
    )).all())
    return {
        "id": c.id, "slug": c.slug, "title": c.title, "description": c.description, "status": c.status, "language": lang_out(c.language),
        "domain": {"code": c.domain.code, "name": c.domain.name},
        "levels": [{"id": lv.id, "position": lv.position, "name": lv.name, "goal": lv.goal, "lessons": [
            {"id": x.id, "position": x.position, "title": x.title, "status": x.status, "steps": len(x.content.get("steps", [])),
             "created_by_ai": x.created_by_ai, "open_flags": flags.get(x.id, 0), "updated_at": x.updated_at}
            for x in lessons if x.level_id == lv.id]} for lv in levels],
    }


class CourseIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(default=None, pattern="^(draft|published)$")


@router.patch("/courses/{course_id}")
async def update_course(course_id: int, body: CourseIn, _: AdminDep, db: SessionDep):
    c = await db.get(Course, course_id)
    if not c:
        raise HTTPException(404)
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(c, k, v)
    await db.commit()
    return {"ok": True}


class LevelIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    goal: str | None = Field(default=None, max_length=1000)


@router.patch("/levels/{level_id}")
async def update_level(level_id: int, body: LevelIn, _: AdminDep, db: SessionDep):
    lv = await db.get(Level, level_id)
    if not lv:
        raise HTTPException(404)
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(lv, k, v)
    await db.commit()
    return {"ok": True}


class NewLessonIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)


@router.post("/levels/{level_id}/lessons", status_code=201)
async def create_lesson(level_id: int, body: NewLessonIn, _: AdminDep, db: SessionDep):
    if not await db.get(Level, level_id):
        raise HTTPException(404)
    pos = (await db.execute(select(func.coalesce(func.max(Lesson.position), 0)).where(Lesson.level_id == level_id))).scalar_one() + 1
    lesson = Lesson(level_id=level_id, position=pos, title=body.title, status="draft", content={"steps": []})
    db.add(lesson)
    await db.commit()
    return {"id": lesson.id}


def _flag_out(f: ContentFlag) -> dict:
    return {"id": f.id, "lesson_id": f.lesson_id, "resource_id": f.resource_id, "step_id": f.step_id, "source": f.source, "rule": f.rule,
            "severity": f.severity, "message": f.message, "detail": f.detail, "status": f.status, "created_at": f.created_at}


def _resource_out(r: LessonResource) -> dict:
    return {"id": r.id, "lesson_id": r.lesson_id, "kind": r.kind, "url": r.url, "title": r.title, "source_domain": r.source_domain,
            "video_id": r.video_id, "start_s": r.start_s, "end_s": r.end_s, "summary_vi": r.summary_vi, "excerpt": r.excerpt,
            "vocab_hits": r.vocab_hits, "coverage": r.coverage, "status": r.status, "link_status": r.link_status, "created_at": r.created_at}


@router.get("/lessons/{lesson_id}")
async def get_lesson(lesson_id: int, user: AdminDep, db: SessionDep):
    lesson, level, course = await load_lesson(db, lesson_id, user)
    flags = (await db.execute(select(ContentFlag).where(ContentFlag.lesson_id == lesson.id, ContentFlag.status == "open").order_by(ContentFlag.severity, ContentFlag.id))).scalars().all()
    res = (await db.execute(select(LessonResource).where(LessonResource.lesson_id == lesson.id).order_by(LessonResource.id))).scalars().all()
    return {"id": lesson.id, "title": lesson.title, "objectives_vi": lesson.objectives_vi, "est_minutes": lesson.est_minutes, "status": lesson.status,
            "version": lesson.version, "content": lesson.content, "created_by_ai": lesson.created_by_ai, "updated_at": lesson.updated_at,
            "course": {"id": course.id, "title": course.title}, "level": {"id": level.id, "position": level.position, "name": level.name},
            "language": lang_out(course.language), "flags": [_flag_out(f) for f in flags], "resources": [_resource_out(r) for r in res]}


class LessonIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    objectives_vi: str = Field(default="", max_length=1000)
    est_minutes: int = Field(default=10, ge=1, le=120)
    content: dict
    version: int  # chống ghi đè khi 2 người cùng sửa


def _schema_errors(e: ValidationError) -> list[str]:
    return [f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()][:30]


@router.put("/lessons/{lesson_id}")
async def save_lesson(lesson_id: int, body: LessonIn, user: AdminDep, db: SessionDep):
    lesson, level, course = await load_lesson(db, lesson_id, user)
    if body.version != lesson.version:
        raise HTTPException(409, "Bài học đã được người khác sửa, hãy tải lại trang")
    try:
        content = LessonContent.model_validate(body.content).model_dump(exclude_none=True)
    except ValidationError as e:
        raise HTTPException(422, {"message": "Nội dung bài học sai cấu trúc", "errors": _schema_errors(e)}) from e
    lesson.title, lesson.objectives_vi, lesson.est_minutes, lesson.content = body.title, body.objectives_vi, body.est_minutes, content
    lesson.version += 1
    if lesson.status == "published":
        lesson.status = "review"  # sửa bài đang chạy → phải duyệt lại
    flags = await revalidate(db, lesson, course.language.code, level.position)
    await db.commit()
    return {"version": lesson.version, "status": lesson.status, "flags": [f.dict() for f in flags]}


class StatusIn(BaseModel):
    status: str = Field(pattern="^(draft|review|published)$")


@router.post("/lessons/{lesson_id}/status")
async def set_lesson_status(lesson_id: int, body: StatusIn, user: AdminDep, db: SessionDep):
    lesson, level, course = await load_lesson(db, lesson_id, user)
    if body.status == "published":
        await revalidate(db, lesson, course.language.code, level.position)
        await db.flush()
        n = await open_errors(db, lesson.id)
        if n:
            await db.commit()
            raise HTTPException(409, f"Còn {n} lỗi mức 'error' chưa xử lý — sửa hoặc bỏ qua trước khi xuất bản")
        if not lesson.content.get("steps"):
            raise HTTPException(409, "Bài học chưa có nội dung")
        lesson.published_at = datetime.now(UTC)
    lesson.status = body.status
    await db.commit()
    return {"status": lesson.status}


@router.delete("/lessons/{lesson_id}", status_code=204)
async def delete_lesson(lesson_id: int, _: AdminDep, db: SessionDep):
    lesson = await db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(404)
    if lesson.status == "published":
        raise HTTPException(409, "Hãy gỡ xuất bản trước khi xóa")
    await db.delete(lesson)
    await db.commit()


class ValidateIn(BaseModel):
    content: dict
    lang: str
    level: int = Field(default=1, ge=1, le=5)


@router.post("/validate")
async def validate_dry(body: ValidateIn, _: AdminDep, db: SessionDep):
    flags = validate_lesson(body.content, body.lang, body.level, await wordlist_for(db, body.lang))
    return {"flags": [f.dict() for f in flags]}


# ---------------- Hàng chờ kiểm duyệt ----------------
@router.get("/flags")
async def list_flags(_: AdminDep, db: SessionDep, status: str = "open", source: str | None = None, limit: int = Query(100, le=500)):
    q = (select(ContentFlag, Lesson.title, Course.title, Course.id).outerjoin(Lesson, Lesson.id == ContentFlag.lesson_id)
         .outerjoin(Level, Level.id == Lesson.level_id).outerjoin(Course, Course.id == Level.course_id)
         .where(ContentFlag.status == status).order_by(ContentFlag.created_at.desc()).limit(limit))
    if source:
        q = q.where(ContentFlag.source == source)
    return [{**_flag_out(f), "lesson_title": lt, "course_title": ct, "course_id": cid} for f, lt, ct, cid in (await db.execute(q)).all()]


class FlagIn(BaseModel):
    status: str = Field(pattern="^(open|fixed|dismissed)$")


@router.patch("/flags/{flag_id}")
async def update_flag(flag_id: int, body: FlagIn, user: AdminDep, db: SessionDep):
    f = await db.get(ContentFlag, flag_id)
    if not f:
        raise HTTPException(404)
    f.status = body.status
    f.resolved_by = user.id if body.status != "open" else None
    f.resolved_at = datetime.now(UTC) if body.status != "open" else None
    await db.commit()
    return _flag_out(f)


# ---------------- Tài liệu thực tế ----------------
YT = re.compile(r"^[A-Za-z0-9_-]{11}$")


def youtube_id(url: str) -> str | None:
    p = urlsplit(url)
    host = (p.hostname or "").removeprefix("www.").removeprefix("m.")
    vid = None
    if host == "youtu.be":
        vid = p.path.strip("/").split("/")[0]
    elif host in ("youtube.com", "youtube-nocookie.com"):
        if p.path == "/watch":
            vid = (parse_qs(p.query).get("v") or [None])[0]
        elif p.path.startswith(("/embed/", "/shorts/", "/live/")):
            vid = p.path.split("/")[2]
    return vid if vid and YT.match(vid) else None


def vocab_terms(content: dict) -> list[str]:
    return [s["term"] for s in content.get("steps", []) if s.get("type") == "vocab_card"]


def coverage(excerpt: str, terms: list[str]) -> tuple[list[str], float | None]:
    if not terms or not excerpt:
        return [], None
    norm = normalize(excerpt)
    hits = [t for t in terms if normalize(t) and normalize(t) in norm]
    return hits, round(len(hits) / len(terms), 2)


class ResourceIn(BaseModel):
    kind: str = Field(pattern="^(article|video|link)$")
    url: str = Field(min_length=8, max_length=2000, pattern=r"^https?://")
    title: str = Field(default="", max_length=300)
    summary_vi: str = Field(default="", max_length=2000)
    excerpt: str = Field(default="", max_length=1500)  # trích ngắn — không lưu toàn văn bài báo
    start_s: int | None = Field(default=None, ge=0)
    end_s: int | None = Field(default=None, ge=0)


@router.post("/lessons/{lesson_id}/resources", status_code=201)
async def add_resource(lesson_id: int, body: ResourceIn, user: AdminDep, db: SessionDep):
    lesson, _, _ = await load_lesson(db, lesson_id, user)
    host = (urlsplit(body.url).hostname or "").removeprefix("www.")
    vid = youtube_id(body.url) if body.kind == "video" else None
    if body.kind == "video" and not vid:
        raise HTTPException(422, "Link video phải là YouTube hợp lệ")
    hits, cov = coverage(body.excerpt, vocab_terms(lesson.content))
    r = LessonResource(lesson_id=lesson.id, kind=body.kind, url=body.url, title=body.title, source_domain=host, video_id=vid,
                       start_s=body.start_s, end_s=body.end_s, summary_vi=body.summary_vi, excerpt=body.excerpt, vocab_hits=hits, coverage=cov)
    db.add(r)
    await db.flush()
    allowed = (await db.execute(select(SourceAllowlist.id).where(or_(SourceAllowlist.domain == host, func.right(host, func.length(SourceAllowlist.domain) + 1) == "." + SourceAllowlist.domain)))).first()
    if body.kind != "video" and not allowed:
        db.add(ContentFlag(lesson_id=lesson.id, resource_id=r.id, source="validator", rule="source_not_allowlisted", severity="warn",
                           message=f"Nguồn {host} chưa có trong danh sách nguồn tin cậy"))
    if cov is not None and cov < 0.2:
        db.add(ContentFlag(lesson_id=lesson.id, resource_id=r.id, source="validator", rule="low_coverage", severity="info",
                           message=f"Tài liệu chỉ chứa {len(hits)} từ vựng của bài"))
    await db.commit()
    return _resource_out(r)


@router.get("/resources")
async def list_resources(_: AdminDep, db: SessionDep, status: str | None = None):
    q = (select(LessonResource, Lesson.title, Course.title).join(Lesson, Lesson.id == LessonResource.lesson_id).join(Level, Level.id == Lesson.level_id)
         .join(Course, Course.id == Level.course_id).order_by(LessonResource.created_at.desc()).limit(200))
    if status:
        q = q.where(LessonResource.status == status)
    return [{**_resource_out(r), "lesson_title": lt, "course_title": ct} for r, lt, ct in (await db.execute(q)).all()]


class ResourcePatch(BaseModel):
    status: str | None = Field(default=None, pattern="^(candidate|approved|rejected|hidden)$")
    title: str | None = Field(default=None, max_length=300)
    summary_vi: str | None = Field(default=None, max_length=2000)


@router.patch("/resources/{resource_id}")
async def update_resource(resource_id: int, body: ResourcePatch, user: AdminDep, db: SessionDep):
    r = await db.get(LessonResource, resource_id)
    if not r:
        raise HTTPException(404)
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(r, k, v)
    if body.status == "approved":
        r.approved_by = user.id
    await db.commit()
    return _resource_out(r)


@router.delete("/resources/{resource_id}", status_code=204)
async def delete_resource(resource_id: int, _: AdminDep, db: SessionDep):
    await db.execute(delete(LessonResource).where(LessonResource.id == resource_id))
    await db.commit()


@router.post("/resources/{resource_id}/questions")
async def resource_questions(resource_id: int, user: AdminDep, db: SessionDep):
    """Grok viết câu hỏi đọc hiểu từ trích đoạn → thêm/cập nhật bước real_world `rw<id>` trong bài (bài chuyển về chờ duyệt)."""
    r = await db.get(LessonResource, resource_id)
    if not r:
        raise HTTPException(404)
    if not r.excerpt:
        raise HTTPException(422, "Cần nhập trích đoạn để AI viết câu hỏi")
    lesson, level, course = await load_lesson(db, r.lesson_id, user)
    try:
        data, tokens = await get_ai().chat_json(prompts.SYSTEM_LESSON, prompts.resource_questions_prompt(course.language.name, r.title, r.excerpt, vocab_terms(lesson.content)))
        step = {"id": f"rw{r.id}", "type": "real_world", "intro_vi": str(data.get("intro_vi", ""))[:500], "questions": data.get("questions", [])}
        LessonContent.model_validate({"steps": [step]})
    except AIUnavailable as e:
        raise HTTPException(503, str(e)) from e
    except ValidationError as e:
        raise HTTPException(502, {"message": "AI trả về câu hỏi sai cấu trúc", "errors": _schema_errors(e)}) from e
    steps = [s for s in lesson.content.get("steps", []) if s.get("id") != step["id"]] + [step]
    lesson.content = {**lesson.content, "steps": steps}
    lesson.version += 1
    if lesson.status == "published":
        lesson.status = "review"
    db.add(AiUsage(user_id=user.id, provider="xai", feature="resource_questions", units=tokens, unit="tokens"))
    await revalidate(db, lesson, course.language.code, level.position)
    await db.commit()
    return {"step": step, "version": lesson.version, "status": lesson.status}


class AllowIn(BaseModel):
    domain: str = Field(min_length=3, max_length=120, pattern=r"^[a-z0-9.-]+\.[a-z]{2,}$")
    lang: str = Field(default="", max_length=10)
    note: str = Field(default="", max_length=300)


@router.get("/allowlist")
async def get_allowlist(_: AdminDep, db: SessionDep):
    rows = (await db.execute(select(SourceAllowlist).order_by(SourceAllowlist.domain))).scalars().all()
    return [{"id": x.id, "domain": x.domain, "lang": x.lang, "note": x.note} for x in rows]


@router.post("/allowlist", status_code=201)
async def add_allowlist(body: AllowIn, _: AdminDep, db: SessionDep):
    await db.execute(insert(SourceAllowlist).values(**body.model_dump()).on_conflict_do_nothing())
    await db.commit()
    return {"ok": True}


@router.delete("/allowlist/{item_id}", status_code=204)
async def del_allowlist(item_id: int, _: AdminDep, db: SessionDep):
    await db.execute(delete(SourceAllowlist).where(SourceAllowlist.id == item_id))
    await db.commit()


class WordItem(BaseModel):
    word: str = Field(min_length=1, max_length=80)
    level: int = Field(ge=1, le=5)


class WordlistIn(BaseModel):
    lang: str
    source: str = Field(default="", max_length=40)
    items: list[WordItem] = Field(max_length=20000)


@router.post("/wordlists")
async def import_wordlist(body: WordlistIn, _: AdminDep, db: SessionDep):
    if not body.items:
        return {"imported": 0}
    stmt = insert(LevelWord).values([{"lang": body.lang, "word": i.word.lower().strip(), "level": i.level, "source": body.source} for i in body.items])
    stmt = stmt.on_conflict_do_update(index_elements=["lang", "word"], set_={"level": stmt.excluded.level, "source": stmt.excluded.source})
    await db.execute(stmt)
    await db.commit()
    return {"imported": len(body.items)}


# ---------------- Người học ----------------
@router.get("/users")
async def list_users(_: AdminDep, db: SessionDep, q: str = "", page: int = Query(1, ge=1), size: int = Query(20, le=100)):
    week_start = stats._week_start(today_local())
    xp = select(UserDailyStats.user_id, func.sum(UserDailyStats.xp).label("xp"), func.sum(UserDailyStats.seconds).label("sec")) \
        .where(UserDailyStats.day >= week_start).group_by(UserDailyStats.user_id).subquery()
    base = select(User, xp.c.xp, xp.c.sec).outerjoin(xp, xp.c.user_id == User.id)
    if q:
        like = f"%{q.lower()}%"
        base = base.where(or_(func.lower(User.name).like(like), User.username.like(like)))
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    rows = (await db.execute(base.order_by(User.last_active_at.desc().nulls_last(), User.id.desc()).offset((page - 1) * size).limit(size))).all()
    return {"total": total, "items": [{"id": u.id, "name": u.name, "username": u.username, "avatar_url": u.avatar_url, "role": u.role, "created_at": u.created_at,
                                       "last_active_at": u.last_active_at, "week_xp": int(x or 0), "week_minutes": round((s or 0) / 60)} for u, x, s in rows]}


@router.get("/users/{user_id}")
async def user_detail(user_id: int, _: AdminDep, db: SessionDep):
    u = await db.get(User, user_id)
    if not u:
        raise HTTPException(404)
    return {"user": {"id": u.id, "name": u.name, "username": u.username, "avatar_url": u.avatar_url, "role": u.role, "created_at": u.created_at, "last_active_at": u.last_active_at,
                     "daily_goal_min": u.daily_goal_min},
            "weekly": await stats.weekly_summary(db, u.id), "courses": await course_progress_for(db, u.id), "weak_points": await weak_points(db, u.id)}


class RoleIn(BaseModel):
    role: str = Field(pattern="^(user|admin)$")


@router.patch("/users/{user_id}/role")
async def set_role(user_id: int, body: RoleIn, admin: AdminDep, db: SessionDep):
    u = await db.get(User, user_id)
    if not u:
        raise HTTPException(404)
    if u.id == admin.id and body.role != "admin":
        raise HTTPException(400, "Không thể tự hạ quyền của chính mình")
    u.role = body.role
    await revoke_all(db, u.id)  # quyền mới có hiệu lực ngay: token cũ (mang role cũ) bị thu hồi
    await db.commit()
    return {"ok": True}


# ---------------- Góp ý ----------------
@router.get("/feedback")
async def list_feedback(_: AdminDep, db: SessionDep, status: str | None = None, type: str | None = None, limit: int = Query(100, le=500)):
    q = select(Feedback, User).join(User, User.id == Feedback.user_id).order_by(Feedback.created_at.desc()).limit(limit)
    if status:
        q = q.where(Feedback.status == status)
    if type:
        q = q.where(Feedback.type == type)
    counts = dict((await db.execute(select(Feedback.status, func.count()).group_by(Feedback.status))).all())
    unread = (await db.execute(select(func.count()).select_from(Feedback).where(Feedback.read_at.is_(None)))).scalar_one()
    items = [{**feedback_out(f, u), "read_at": f.read_at} for f, u in (await db.execute(q)).all()]
    return {"counts": counts, "unread": unread, "items": items}


@router.post("/feedback/read-all")
async def read_all_feedback(_: AdminDep, db: SessionDep):
    """Đánh dấu mọi góp ý chưa đọc là đã đọc."""
    res = await db.execute(update(Feedback).where(Feedback.read_at.is_(None)).values(read_at=func.now()))
    await db.commit()
    return {"marked": res.rowcount or 0}


@router.post("/feedback/{fb_id}/read")
async def read_feedback(fb_id: int, _: AdminDep, db: SessionDep):
    """Đánh dấu một góp ý là đã đọc (gọi lại nhiều lần vẫn an toàn)."""
    f = await db.get(Feedback, fb_id)
    if not f:
        raise HTTPException(404)
    if f.read_at is None:
        f.read_at = datetime.now(UTC)
        await db.commit()
    return {"id": f.id, "read_at": f.read_at}


class FeedbackPatch(BaseModel):
    status: str = Field(pattern="^(new|in_progress|resolved|wont_fix)$")
    reply: str = Field(default="", max_length=2000)


@router.patch("/feedback/{fb_id}")
async def update_feedback(fb_id: int, body: FeedbackPatch, user: AdminDep, db: SessionDep):
    f = await db.get(Feedback, fb_id)
    if not f:
        raise HTTPException(404)
    f.status, f.reply = body.status, body.reply
    if f.read_at is None:  # xử lý nghĩa là đã đọc
        f.read_at = datetime.now(UTC)
    f.resolved_by = user.id if body.status in ("resolved", "wont_fix") else None
    await db.commit()
    await db.refresh(f)
    return {**feedback_out(f), "read_at": f.read_at}


# ---------------- Tạo bài bằng AI ----------------
class GenerateIn(BaseModel):
    level_id: int
    count: int = Field(default=3, ge=1, le=10)
    hint: str = Field(default="", max_length=1000)


def _job_out(j: AiJob) -> dict:
    return {"id": j.id, "kind": j.kind, "params": j.params, "status": j.status, "stage": j.stage, "total": j.total, "done": j.done,
            "failed": j.failed, "flag_count": j.flag_count, "result": j.result, "error": j.error, "created_at": j.created_at, "updated_at": j.updated_at}


@router.post("/ai/generate", status_code=202)
async def ai_generate(body: GenerateIn, user: AdminDep, db: SessionDep):
    if not get_ai().enabled:
        raise HTTPException(503, "Chưa cấu hình XAI_API_KEY trên server")
    level = await db.get(Level, body.level_id)
    if not level:
        raise HTTPException(404, "Không tìm thấy cấp độ")
    running = (await db.execute(select(func.count()).select_from(AiJob).where(AiJob.status.in_(("queued", "running"))))).scalar_one()
    if running >= 3:
        raise HTTPException(429, "Đang có 3 lượt tạo bài chạy, đợi xong rồi tạo tiếp")
    job = AiJob(kind="generate_level", params={**body.model_dump(), "course_id": level.course_id}, created_by=user.id, stage="Đang xếp hàng")
    db.add(job)
    await db.commit()
    await queue.enqueue("plan-level", {"job_id": job.id})
    await db.refresh(job)
    return _job_out(job)


@router.get("/ai/jobs")
async def ai_jobs(_: AdminDep, db: SessionDep):
    rows = (await db.execute(select(AiJob).order_by(AiJob.id.desc()).limit(30))).scalars().all()
    return [_job_out(j) for j in rows]


@router.get("/ai/jobs/{job_id}")
async def ai_job(job_id: int, _: AdminDep, db: SessionDep):
    j = await db.get(AiJob, job_id)
    if not j:
        raise HTTPException(404)
    lessons = []
    if j.status in ("done", "running"):
        lessons = [{"id": x.id, "title": x.title, "status": x.status} for x in (await db.execute(
            select(Lesson).where(Lesson.level_id == j.params["level_id"], Lesson.created_by_ai, Lesson.updated_at >= j.created_at).order_by(Lesson.position)
        )).scalars().all()]
    return {**_job_out(j), "lessons": lessons}


@router.get("/languages")
async def admin_languages(_: AdminDep, db: SessionDep):
    return [lang_out(x) for x in (await db.execute(select(Language).order_by(Language.id))).scalars().all()]
