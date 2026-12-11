from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select

from app.config import get_settings
from app.content.schemas import STEP_LABEL_VI
from app.models import Attempt, ContentFlag, Course, Enrollment, Feedback, Lesson, LessonProgress, Level, SpeechAttempt, User
from app.routers.common import lang_out
from app.security import SessionDep, UserDep
from app.services import stats
from app.services.quota import enforce_daily

router = APIRouter(tags=["me"])


async def course_progress_for(db, user_id: int) -> list[dict]:
    rows = (
        await db.execute(select(Enrollment, Course).join(Course, Course.id == Enrollment.course_id).where(Enrollment.user_id == user_id).order_by(Enrollment.last_seen_at.desc()))
    ).all()
    out = []
    for e, c in rows:
        total = (await db.execute(select(func.count(Lesson.id)).join(Level).where(Level.course_id == c.id, Lesson.status == "published"))).scalar_one()
        done = (await db.execute(
            select(func.count()).select_from(LessonProgress).join(Lesson, Lesson.id == LessonProgress.lesson_id).join(Level)
            .where(Level.course_id == c.id, LessonProgress.user_id == user_id, LessonProgress.status == "completed", Lesson.status == "published")
        )).scalar_one()
        out.append({"course_id": c.id, "slug": c.slug, "title": c.title, "language": lang_out(c.language), "total": total, "completed": done,
                    "current_lesson_id": e.current_lesson_id, "last_seen_at": e.last_seen_at})
    return out


async def weak_points(db, user_id: int) -> list[dict]:
    since = datetime.now(UTC) - timedelta(days=14)
    rows = (
        await db.execute(
            select(Attempt.type, func.count(), func.avg(case((Attempt.is_correct, 1.0), else_=0.0)))
            .where(Attempt.user_id == user_id, Attempt.created_at >= since, Attempt.is_correct.is_not(None))
            .group_by(Attempt.type)
        )
    ).all()
    out = [{"kind": "step_type", "type": t, "label": STEP_LABEL_VI.get(t, t), "attempts": n, "accuracy": round(float(acc or 0), 2)}
           for t, n, acc in rows if n >= 3 and float(acc or 0) < 0.7]
    words = (
        await db.execute(
            select(SpeechAttempt.reference_text, func.avg(SpeechAttempt.overall), func.count())
            .where(SpeechAttempt.user_id == user_id, SpeechAttempt.created_at >= since)
            .group_by(SpeechAttempt.reference_text).having(func.avg(SpeechAttempt.overall) < 70)
            .order_by(func.avg(SpeechAttempt.overall)).limit(5)
        )
    ).all()
    out += [{"kind": "pronunciation", "text": t, "label": "Phát âm", "attempts": n, "score": round(float(s))} for t, s, n in words]
    return sorted(out, key=lambda x: x.get("accuracy", (x.get("score") or 0) / 100))[:8]


@router.get("/me/progress")
async def my_progress(user: UserDep, db: SessionDep):
    return {
        "weekly": await stats.weekly_summary(db, user.id),
        "courses": await course_progress_for(db, user.id),
        "weak_points": await weak_points(db, user.id),
        "daily_goal_min": user.daily_goal_min,
    }


class FeedbackIn(BaseModel):
    type: str = Field(pattern="^(content_error|feature|bug|other)$")
    rating: int | None = Field(default=None, ge=1, le=5)
    message: str = Field(min_length=5, max_length=3000)
    course_id: int | None = None
    lesson_id: int | None = None
    step_id: str | None = Field(default=None, max_length=40)
    page: str = Field(default="", max_length=200)


def feedback_out(f: Feedback, user: User | None = None) -> dict:
    d = {"id": f.id, "type": f.type, "rating": f.rating, "message": f.message, "course_id": f.course_id, "lesson_id": f.lesson_id,
         "step_id": f.step_id, "page": f.page, "status": f.status, "reply": f.reply, "created_at": f.created_at, "updated_at": f.updated_at}
    if user:
        d["user"] = {"id": user.id, "name": user.name, "username": user.username}
    return d


@router.post("/feedback", status_code=201)
async def create_feedback(body: FeedbackIn, user: UserDep, db: SessionDep, user_agent: str | None = Header(default=None)):
    await enforce_daily(db, Feedback, user.id, get_settings().feedback_daily_limit, "gửi góp ý")
    course_id = body.course_id
    if body.lesson_id:
        lesson = await db.get(Lesson, body.lesson_id)
        if not lesson:
            raise HTTPException(404, "Không tìm thấy bài học")
        level = await db.get(Level, lesson.level_id)
        course_id = level.course_id
    elif course_id and not await db.get(Course, course_id):
        raise HTTPException(404, "Không tìm thấy khóa học")
    f = Feedback(user_id=user.id, type=body.type, rating=body.rating, message=body.message.strip(), course_id=course_id,
                 lesson_id=body.lesson_id, step_id=body.step_id, page=body.page, user_agent=(user_agent or "")[:300])
    db.add(f)
    await db.flush()
    if body.type == "content_error" and body.lesson_id:
        db.add(ContentFlag(lesson_id=body.lesson_id, step_id=body.step_id, source="user_report", rule="user_report", severity="warn",
                           message=body.message.strip()[:500], detail={"feedback_id": f.id, "user_id": user.id}))
    await db.commit()
    await db.refresh(f)
    return feedback_out(f)


@router.get("/feedback/mine")
async def my_feedback(user: UserDep, db: SessionDep):
    rows = (await db.execute(select(Feedback).where(Feedback.user_id == user.id).order_by(Feedback.created_at.desc()).limit(50))).scalars().all()
    return [feedback_out(f) for f in rows]
