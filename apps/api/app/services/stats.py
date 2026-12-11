"""Thống kê học tập.

- Mỗi lượt làm bài: 1 INSERT attempts + 1 UPSERT user_daily_stats  → O(1).
- Trang tiến độ: đọc ≤ 14 ngày × 5 kỹ năng = 70 dòng.
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.content.schemas import SKILLS
from app.models import LessonProgress, UserDailyStats


def today_local(now: datetime | None = None) -> date:
    tz = ZoneInfo(get_settings().timezone)
    return (now.astimezone(tz) if now else datetime.now(tz)).date()


def xp_for(is_correct: bool | None, score: float | None) -> int:
    if is_correct is None and score is None:
        return 2  # thẻ học
    return 10 if is_correct else 3


async def bump(
    db: AsyncSession,
    user_id: int,
    skill: str,
    *,
    is_correct: bool | None,
    score: float | None,
    seconds: int,
    new_items: int = 0,
    day: date | None = None,
) -> None:
    graded = 0 if is_correct is None else 1
    vals = dict(
        attempts=1,
        correct=1 if is_correct else 0,
        graded=graded,
        score_sum=float(score or 0) if graded else 0.0,
        seconds=max(0, min(seconds, 600)),
        xp=xp_for(is_correct, score),
        new_items=new_items,
    )
    stmt = insert(UserDailyStats).values(user_id=user_id, day=day or today_local(), skill=skill, **vals)
    stmt = stmt.on_conflict_do_update(
        index_elements=["user_id", "day", "skill"],
        set_={k: getattr(UserDailyStats, k) + getattr(stmt.excluded, k) for k in vals},
    )
    await db.execute(stmt)


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


async def weekly_summary(db: AsyncSession, user_id: int, today: date | None = None) -> dict:
    """Tuần này (thứ 2 → hôm nay) so với cùng khoảng của tuần trước."""
    today = today or today_local()
    this_start = _week_start(today)
    last_start = this_start - timedelta(days=7)
    last_end = today - timedelta(days=7)
    rows = (
        await db.execute(
            select(UserDailyStats).where(UserDailyStats.user_id == user_id, UserDailyStats.day >= last_start, UserDailyStats.day <= today)
        )
    ).scalars().all()

    def agg(start: date, end: date) -> dict:
        out = {k: {"attempts": 0, "correct": 0, "graded": 0, "seconds": 0, "xp": 0, "new_items": 0} for k in SKILLS}
        for r in rows:
            if start <= r.day <= end and r.skill in out:
                o = out[r.skill]
                for k in o:
                    o[k] += getattr(r, k)
        for o in out.values():
            o["accuracy"] = round(o["correct"] / o["graded"], 3) if o["graded"] else None
        return out

    this, last = agg(this_start, today), agg(last_start, last_end)

    def totals(d: dict) -> dict:
        t = {k: sum(v[k] for v in d.values()) for k in ("attempts", "correct", "graded", "seconds", "xp", "new_items")}
        t["accuracy"] = round(t["correct"] / t["graded"], 3) if t["graded"] else None
        t["minutes"] = round(t["seconds"] / 60)
        return t

    days = []
    for i in range(7):
        d = this_start + timedelta(days=i)
        minutes = sum(r.seconds for r in rows if r.day == d) / 60
        prev = sum(r.seconds for r in rows if r.day == d - timedelta(days=7)) / 60
        days.append({"day": d.isoformat(), "minutes": round(minutes, 1), "last_week_minutes": round(prev, 1), "future": d > today})

    return {
        "week_start": this_start.isoformat(),
        "today": today.isoformat(),
        "skills": [{"skill": k, "this_week": this[k], "last_week": last[k]} for k in SKILLS],
        "totals": {"this_week": totals(this), "last_week": totals(last)},
        "days": days,
        "streak": await streak(db, user_id, today),
    }


async def streak(db: AsyncSession, user_id: int, today: date) -> int:
    """Số ngày liên tiếp có học: chỉ cần làm 1 bước bất kỳ hoặc hoàn thành 1 bài trong ngày."""
    since = today - timedelta(days=366)
    have = set((await db.execute(select(UserDailyStats.day).where(UserDailyStats.user_id == user_id, UserDailyStats.day > since).distinct())).scalars().all())
    tz = get_settings().timezone
    done_day = func.date(func.timezone(tz, LessonProgress.completed_at))
    have |= set((await db.execute(select(done_day).where(LessonProgress.user_id == user_id, LessonProgress.completed_at.is_not(None)).distinct())).scalars().all())
    d = today if today in have else today - timedelta(days=1)  # chưa học hôm nay vẫn giữ chuỗi
    n = 0
    while d in have:
        n += 1
        d -= timedelta(days=1)
    return n


async def platform_summary(db: AsyncSession, today: date | None = None) -> dict:
    """Số liệu cho admin: tuần này vs tuần trước, theo kỹ năng, toàn hệ thống."""
    today = today or today_local()
    this_start = _week_start(today)
    last_start, last_end = this_start - timedelta(days=7), today - timedelta(days=7)

    async def agg(start: date, end: date):
        q = (
            select(
                UserDailyStats.skill,
                func.sum(UserDailyStats.attempts),
                func.sum(UserDailyStats.correct),
                func.sum(UserDailyStats.graded),
                func.sum(UserDailyStats.seconds),
                func.count(func.distinct(UserDailyStats.user_id)),
            )
            .where(UserDailyStats.day.between(start, end))
            .group_by(UserDailyStats.skill)
        )
        res = {k: {"attempts": 0, "correct": 0, "graded": 0, "seconds": 0, "learners": 0, "accuracy": None} for k in SKILLS}
        for skill, a, c, g, s, u in (await db.execute(q)).all():
            if skill in res:
                res[skill] = {"attempts": int(a), "correct": int(c), "graded": int(g), "seconds": int(s), "learners": int(u), "accuracy": round(c / g, 3) if g else None}
        active = (await db.execute(select(func.count(func.distinct(UserDailyStats.user_id))).where(UserDailyStats.day.between(start, end)))).scalar_one()
        return res, int(active)

    this, active_this = await agg(this_start, today)
    last, active_last = await agg(last_start, last_end)
    return {
        "week_start": this_start.isoformat(),
        "active_learners": {"this_week": active_this, "last_week": active_last},
        "skills": [{"skill": k, "this_week": this[k], "last_week": last[k]} for k in SKILLS],
    }
