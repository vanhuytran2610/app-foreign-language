"""Seed dữ liệu gốc (chạy lại nhiều lần không sao).

    uv run python -m app.seed.run            # ngôn ngữ, lĩnh vực, 15 khóa × 5 cấp, bài mẫu, tài khoản admin
    uv run python -m app.seed.run --demo     # thêm học viên demo có lịch sử học 14 ngày (chỉ dùng ở dev)
"""

import asyncio
import random
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.config import get_settings
from app.content.schemas import skill_of
from app.content.validation import validate_lesson
from app.db import session_maker
from app.models import Attempt, Course, Domain, Enrollment, Feedback, Language, Lesson, LessonProgress, Level, SourceAllowlist, User
from app.security import hash_password
from app.seed import curriculum, lessons_en, lessons_ko, lessons_zh
from app.services import stats

LANGUAGES = [
    dict(code="en", name="Tiếng Anh", native_name="English", reading_system="none", tts_lang="en", azure_locale="en-US", speech_lang="en-US", color="#2b59ff"),
    dict(code="zh", name="Tiếng Trung", native_name="中文", reading_system="pinyin", tts_lang="zh", azure_locale="zh-CN", speech_lang="zh-CN", color="#e5484d"),
    dict(code="ko", name="Tiếng Hàn", native_name="한국어", reading_system="romaja", tts_lang="ko", azure_locale="ko-KR", speech_lang="ko-KR", color="#12a594"),
]
DOMAINS = [
    dict(code="comm", name="Giao tiếp", position=1),
    dict(code="office", name="Văn phòng", position=2),
    dict(code="hotel", name="Khách sạn / Resort", position=3),
    dict(code="restaurant", name="Nhà hàng", position=4),
    dict(code="it", name="CNTT", position=5),
]
LEVELS = [
    ("Nhập môn", "Chào hỏi, từ vựng nền tảng và mẫu câu cố định của lĩnh vực."),
    ("Cơ bản", "Xử lý tình huống quen thuộc bằng câu ngắn, đúng ngữ pháp."),
    ("Sơ trung cấp", "Hỏi – đáp chi tiết, giải thích đơn giản, nghe hiểu hội thoại chậm."),
    ("Trung cấp", "Xử lý tình huống phát sinh, phàn nàn, thương lượng."),
    ("Vận dụng", "Dùng tài liệu thực tế (báo, video) và tình huống công việc trọn vẹn."),
]
DESCRIPTIONS = {
    "comm": "Giao tiếp hằng ngày: chào hỏi, làm quen, hỏi đường, mua sắm, hẹn gặp.",
    "office": "Tiếng nói nơi công sở: họp, email, gọi điện, báo cáo công việc.",
    "hotel": "Lễ tân, buồng phòng, đặt phòng, xử lý yêu cầu và phàn nàn của khách.",
    "restaurant": "Đón khách, giới thiệu món, gọi món, thanh toán, xử lý phàn nàn.",
    "it": "Từ vựng kỹ thuật, họp scrum, báo lỗi, review code, làm việc với khách hàng nước ngoài.",
}
ALLOWLIST = [
    ("bbc.com", "en", "BBC"), ("bbc.co.uk", "en", "BBC"), ("voanews.com", "en", "VOA"), ("learningenglish.voanews.com", "en", "VOA Learning English"),
    ("theguardian.com", "en", "The Guardian"), ("xinhuanet.com", "zh", "Tân Hoa Xã"), ("people.com.cn", "zh", "Nhân Dân Nhật báo"),
    ("chinadaily.com.cn", "zh", "China Daily"), ("yna.co.kr", "ko", "Yonhap"), ("kbs.co.kr", "ko", "KBS"), ("koreaherald.com", "ko", "Korea Herald"),
]
SEED_LESSONS = {"zh": lessons_zh.LESSONS, "en": lessons_en.LESSONS, "ko": lessons_ko.LESSONS}


async def _upsert_lesson(db, level_id: int, pos: int, data: dict, lang: str, level: int, slug: str) -> str:
    """Thêm bài mới; cập nhật bài seed cũ nếu nội dung file đổi. Bài admin đã sửa (version > 1) thì giữ nguyên."""
    content = {"steps": data["steps"]}
    lesson = (await db.execute(select(Lesson).where(Lesson.level_id == level_id, Lesson.position == pos))).scalar_one_or_none()
    if lesson and (lesson.version > 1 or lesson.created_by_ai):
        return "giữ nguyên (admin đã sửa)"
    if lesson and lesson.content == content and lesson.title == data["title"]:
        return "không đổi"
    errors = [f for f in validate_lesson(content, lang, level) if f.severity == "error"]
    for f in errors:
        print(f"  [error] {slug} / cấp {level} / {data['title']} / {f.step_id}: {f.message}")
    status = "draft" if errors else "published"
    fields = dict(title=data["title"], objectives_vi=data["objectives_vi"], est_minutes=data.get("est_minutes", 12), content=content,
                  status=status, published_at=None if errors else datetime.now(UTC))
    if lesson:
        for k, v in fields.items():
            setattr(lesson, k, v)
        return "cập nhật"
    db.add(Lesson(level_id=level_id, position=pos, **fields))
    return "thêm mới" if not errors else "thêm mới (nháp, có lỗi)"


async def seed_base(db) -> None:
    s = get_settings()
    counts: Counter[str] = Counter()
    for lang in LANGUAGES:
        await db.execute(insert(Language).values(**lang).on_conflict_do_update(index_elements=["code"], set_=lang))
    for d in DOMAINS:
        await db.execute(insert(Domain).values(**d).on_conflict_do_update(index_elements=["code"], set_=d))
    for dom, lang, note in ALLOWLIST:
        await db.execute(insert(SourceAllowlist).values(domain=dom, lang=lang, note=note).on_conflict_do_nothing())
    await db.flush()
    langs = {x.code: x for x in (await db.execute(select(Language))).scalars()}
    doms = {x.code: x for x in (await db.execute(select(Domain))).scalars()}
    for lc, lang in langs.items():
        for dc, dom in doms.items():
            slug = f"{lc}-{dc}"
            course = (await db.execute(select(Course).where(Course.slug == slug))).scalar_one_or_none()
            if not course:
                course = Course(language_id=lang.id, domain_id=dom.id, slug=slug, title=f"{lang.name} {dom.name}", description=DESCRIPTIONS[dc], status="published")
                db.add(course)
                await db.flush()
            for i, (name, goal) in enumerate(LEVELS, start=1):
                level = (await db.execute(select(Level).where(Level.course_id == course.id, Level.position == i))).scalar_one_or_none()
                if not level:
                    level = Level(course_id=course.id, position=i, name=name, goal=goal)
                    db.add(level)
                    await db.flush()
                items = (SEED_LESSONS.get(lc, {}).get(dc, []) if i == 1 else []) + curriculum.load(lc, dc, i)
                for pos, data in enumerate(items, start=1):
                    counts[await _upsert_lesson(db, level.id, pos, data, lc, i, slug)] += 1
    print("  Bài học: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    admin = (await db.execute(select(User).where(User.username == s.admin_username.lower()))).scalar_one_or_none()
    if not admin:
        db.add(User(username=s.admin_username.lower(), password_hash=hash_password(s.admin_password), name="Quản trị viên", role="admin"))
        print(f"  Tạo tài khoản admin: {s.admin_username}")
    await db.commit()


DEMO_USERNAME = "hocvien"
DEMO_PASSWORD = "hocvien123"


async def seed_demo(db) -> None:
    """Học viên mẫu + lịch sử 14 ngày để xem trang tiến độ và thống kê admin. Không chạy ở production."""
    if get_settings().is_prod:
        raise SystemExit("Không seed dữ liệu demo trên production")
    user = (await db.execute(select(User).where(User.username == DEMO_USERNAME))).scalar_one_or_none()
    if user:
        print("  Học viên demo đã có, bỏ qua")
        return
    user = User(username=DEMO_USERNAME, password_hash=hash_password(DEMO_PASSWORD), name="Học viên demo", role="user")
    db.add(user)
    await db.flush()
    rnd = random.Random(42)
    lessons = (await db.execute(select(Lesson).where(Lesson.status == "published").order_by(Lesson.id))).scalars().all()
    today = stats.today_local()
    for back in range(13, -1, -1):
        if rnd.random() < 0.2:
            continue
        day = today - timedelta(days=back)
        for lesson in rnd.sample(lessons, k=min(2, len(lessons))):
            for step in lesson.content["steps"]:
                if step["type"] in ("vocab_card", "grammar_card"):
                    ok, score = None, None
                else:
                    ok = rnd.random() < (0.6 + 0.02 * (13 - back))
                    score = 1.0 if ok else 0.0
                skill = skill_of(step["type"])
                secs = rnd.randint(8, 40)
                at = datetime.combine(day, datetime.min.time(), tzinfo=UTC) + timedelta(hours=12)
                db.add(Attempt(user_id=user.id, lesson_id=lesson.id, step_id=step["id"], type=step["type"], skill=skill, answer=None,
                               is_correct=ok, score=score, duration_ms=secs * 1000, created_at=at))
                await stats.bump(db, user.id, skill, is_correct=ok, score=score, seconds=secs, new_items=1 if step["type"] == "vocab_card" else 0, day=day)
    for lesson in lessons[:3]:
        db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, status="completed", best_score=0.85, completed_at=datetime.now(UTC)))
        level = await db.get(Level, lesson.level_id)
        await db.execute(insert(Enrollment).values(user_id=user.id, course_id=level.course_id, current_lesson_id=lesson.id).on_conflict_do_nothing())
    db.add(Feedback(user_id=user.id, type="feature", rating=4, message="Mong có thêm bài luyện nghe dài hơn cho tiếng Trung khách sạn.", page="/feedback"))
    await db.commit()
    print(f"  Tạo học viên demo: {DEMO_USERNAME}")


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    async with session_maker()() as db:
        await seed_base(db)
        if "--demo" in sys.argv:
            await seed_demo(db)
    print("Seed xong.")


if __name__ == "__main__":
    asyncio.run(main())
