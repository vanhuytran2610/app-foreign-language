from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models import Course, Language, Lesson, Level, User


def lang_out(lang: Language) -> dict:
    return {
        "code": lang.code, "name": lang.name, "native_name": lang.native_name, "reading_system": lang.reading_system,
        "speech_lang": lang.speech_lang, "color": lang.color,
    }


async def load_lesson(db: AsyncSession, lesson_id: int, user: User | None = None) -> tuple[Lesson, Level, Course]:
    """Người dùng chỉ xem được bài đã xuất bản; admin xem được mọi trạng thái (xem trước)."""
    row = (
        await db.execute(
            select(Lesson, Level, Course)
            .join(Level, Lesson.level_id == Level.id)
            .join(Course, Level.course_id == Course.id)
            .options(joinedload(Course.language), joinedload(Course.domain))
            .where(Lesson.id == lesson_id)
        )
    ).first()
    if not row:
        raise HTTPException(404, "Không tìm thấy bài học")
    lesson, level, course = row
    staff = user is not None and user.role == "admin"
    if not staff and (lesson.status != "published" or course.status != "published"):
        raise HTTPException(404, "Không tìm thấy bài học")
    return lesson, level, course
