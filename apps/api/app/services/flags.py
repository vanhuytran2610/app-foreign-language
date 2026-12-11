from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.content.validation import Flag, validate_lesson
from app.models import ContentFlag, Lesson, LevelWord


async def wordlist_for(db: AsyncSession, lang: str) -> dict[str, int]:
    rows = (await db.execute(select(LevelWord.word, LevelWord.level).where(LevelWord.lang == lang))).all()
    return {w.lower(): lv for w, lv in rows}


async def revalidate(db: AsyncSession, lesson: Lesson, lang: str, level_pos: int) -> list[Flag]:
    """Chạy lại validator; đóng các cờ validator cũ còn mở rồi ghi cờ mới."""
    flags = validate_lesson(lesson.content, lang, level_pos, await wordlist_for(db, lang))
    await db.execute(
        update(ContentFlag)
        .where(ContentFlag.lesson_id == lesson.id, ContentFlag.source == "validator", ContentFlag.status == "open")
        .values(status="fixed", resolved_at=datetime.now(UTC))
    )
    for f in flags:
        db.add(ContentFlag(lesson_id=lesson.id, step_id=f.step_id, source="validator", rule=f.rule, severity=f.severity, message=f.message, detail=f.detail))
    return flags


async def open_errors(db: AsyncSession, lesson_id: int) -> int:
    from sqlalchemy import func

    q = select(func.count()).select_from(ContentFlag).where(ContentFlag.lesson_id == lesson_id, ContentFlag.status == "open", ContentFlag.severity == "error")
    return (await db.execute(q)).scalar_one()
