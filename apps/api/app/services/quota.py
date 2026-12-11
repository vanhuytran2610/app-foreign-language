"""Giới hạn số lần/ngày cho các thao tác tốn tiền hoặc dễ bị spam (đếm trực tiếp trên DB, có index)."""

from datetime import datetime, time
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.services.stats import today_local


def day_start_utc() -> datetime:
    tz = ZoneInfo(get_settings().timezone)
    return datetime.combine(today_local(), time.min, tzinfo=tz)


async def enforce_daily(db: AsyncSession, model, user_id: int, limit: int, what: str, *extra) -> None:
    q = select(func.count()).select_from(model).where(model.user_id == user_id, model.created_at >= day_start_utc(), *extra)
    if (await db.execute(q)).scalar_one() >= limit:
        raise HTTPException(429, f"Bạn đã dùng hết {limit} lượt {what} hôm nay, quay lại vào ngày mai nhé")
