from datetime import date

from sqlalchemy import select

from app.models import ContentFlag, Lesson, UserDailyStats
from app.services import stats
from tests.conftest import lesson_id


async def test_auth_flow(anon, learner):
    assert (await anon.get("/api/auth/me")).status_code == 401
    me = (await learner.get("/api/auth/me")).json()
    assert me["username"] == "an" and me["role"] == "user"
    r = await anon.post("/api/auth/register", json={"username": "AN", "name": "Trùng", "password": "matkhau123", "confirm_password": "matkhau123"})
    assert r.status_code == 409
    assert (await anon.post("/api/auth/login", json={"username": "an", "password": "sai-mat-khau"})).status_code == 401


async def test_csrf_header_required(app):
    import httpx

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        r = await c.post("/api/auth/login", json={"username": "admin", "password": "admin12345"})
        assert r.status_code == 403


async def test_learner_cannot_use_admin(learner):
    assert (await learner.get("/api/admin/overview")).status_code == 403


async def test_catalog(learner):
    courses = (await learner.get("/api/courses")).json()
    assert len(courses) == 15
    assert {c["language"]["code"] for c in courses} == {"en", "zh", "ko"}
    zh_hotel = next(c for c in courses if c["slug"] == "zh-hotel")
    assert zh_hotel["lessons_total"] == 1 and zh_hotel["lessons_completed"] == 0
    detail = (await learner.get("/api/courses/zh-hotel")).json()
    assert [lv["position"] for lv in detail["levels"]] == [1, 2, 3, 4, 5]
    assert detail["next_lesson_id"] == detail["levels"][0]["lessons"][0]["id"]


async def test_lesson_attempts_and_stats(learner, db):
    lid = await lesson_id(learner)
    lesson = (await learner.get(f"/api/lessons/{lid}")).json()
    assert len(lesson["content"]["steps"]) >= 15 and lesson["language"]["code"] == "zh"

    ok = (await learner.post(f"/api/lessons/{lid}/attempts", json={"step_id": "t1", "answer": 1, "duration_ms": 4000})).json()
    bad = (await learner.post(f"/api/lessons/{lid}/attempts", json={"step_id": "dc1", "answer": "fang jian", "duration_ms": 9000})).json()
    card = (await learner.post(f"/api/lessons/{lid}/attempts", json={"step_id": "v1", "duration_ms": 3000})).json()
    assert ok["is_correct"] is True and bad["is_correct"] is False and bad["expected"] == "房卡 (fángkǎ)" and card["is_correct"] is None
    assert (await learner.post(f"/api/lessons/{lid}/attempts", json={"step_id": "khong-co"})).status_code == 404
    assert (await learner.post(f"/api/lessons/{lid}/attempts", json={"step_id": "p1"})).status_code == 400

    rows = {r.skill: r for r in (await db.execute(select(UserDailyStats))).scalars()}
    assert rows["pronunciation"].correct == 1 and rows["vocab"].attempts == 2 and rows["vocab"].new_items == 1
    assert rows["vocab"].graded == 1 and rows["vocab"].seconds == 12

    assert (await learner.post(f"/api/lessons/{lid}/complete", json={"score": 0.8})).status_code == 200
    assert (await learner.post(f"/api/lessons/{lid}/complete", json={"score": 0.5})).status_code == 200
    detail = (await learner.get("/api/courses/zh-hotel")).json()
    first = detail["levels"][0]["lessons"][0]
    assert first["status"] == "completed" and first["best_score"] == 0.8


async def test_unpublished_lesson_hidden_from_learner(learner, admin, db):
    lid = await lesson_id(learner)
    lesson = await db.get(Lesson, lid)
    lesson.status = "draft"
    await db.commit()
    assert (await learner.get(f"/api/lessons/{lid}")).status_code == 404
    assert (await admin.get(f"/api/lessons/{lid}")).status_code == 200  # admin xem trước được


async def test_tts_only_for_lesson_text(learner):
    lid = await lesson_id(learner)
    assert (await learner.get(f"/api/lessons/{lid}/tts", params={"text": "câu bất kỳ để spam"})).status_code == 400
    assert (await learner.get(f"/api/lessons/{lid}/tts", params={"text": "房卡"})).status_code == 404  # chưa có key → trình duyệt tự đọc


async def test_tts_cached_once(learner):
    from tests.conftest import FakeXAI

    fake = FakeXAI().install()
    lid = await lesson_id(learner)
    for _ in range(2):
        r = await learner.get(f"/api/lessons/{lid}/tts", params={"text": "房卡"}, follow_redirects=False)
        assert r.status_code == 302
    assert len([c for c in fake.calls if c["path"] == "tts"]) == 1
    audio = await learner.get(r.headers["location"])
    assert audio.status_code == 200 and audio.content == b"ID3fake-mp3"


async def test_weekly_summary_compares_same_period(db, learner):
    uid = (await learner.get("/api/auth/me")).json()["id"]
    # Thứ năm 10/12/2026: tuần này = T2 7/12 → T5 10/12; tuần trước = T2 30/11 → T5 3/12 (không tính T6–CN tuần trước)
    for d, n in [(date(2026, 12, 7), 3), (date(2026, 12, 10), 2), (date(2026, 11, 30), 1), (date(2026, 12, 5), 5)]:
        for _ in range(n):
            await stats.bump(db, uid, "vocab", is_correct=True, score=1, seconds=60, day=d)
    await db.commit()
    s = await stats.weekly_summary(db, uid, today=date(2026, 12, 10))
    vocab = next(x for x in s["skills"] if x["skill"] == "vocab")
    assert vocab["this_week"]["attempts"] == 5 and vocab["last_week"]["attempts"] == 1
    assert s["days"][3]["minutes"] == 2 and s["days"][4]["future"] is True
    assert s["streak"] == 1


async def test_progress_endpoint(learner):
    lid = await lesson_id(learner)
    await learner.get(f"/api/lessons/{lid}")
    for _ in range(3):
        await learner.post(f"/api/lessons/{lid}/attempts", json={"step_id": "t1", "answer": 0})
    p = (await learner.get("/api/me/progress")).json()
    assert p["courses"][0]["slug"] == "zh-hotel"
    assert p["weekly"]["totals"]["this_week"]["attempts"] == 3
    assert any(w["type"] == "tone_pick" for w in p["weak_points"])


async def test_feedback_creates_flag_and_rate_limit(learner, db):
    lid = await lesson_id(learner)
    r = await learner.post("/api/feedback", json={"type": "content_error", "message": "Đáp án câu t1 hình như sai", "lesson_id": lid, "step_id": "t1"})
    assert r.status_code == 201 and r.json()["status"] == "new" and r.json()["course_id"]
    flag = (await db.execute(select(ContentFlag).where(ContentFlag.source == "user_report"))).scalar_one()
    assert flag.lesson_id == lid and flag.step_id == "t1"
    assert (await learner.post("/api/feedback", json={"type": "bug", "message": "ngắn"})).status_code == 422
    for _ in range(9):
        assert (await learner.post("/api/feedback", json={"type": "feature", "message": "Thêm bài nghe dài"})).status_code == 201
    assert (await learner.post("/api/feedback", json={"type": "feature", "message": "Thêm bài nghe dài"})).status_code == 429
    assert len((await learner.get("/api/feedback/mine")).json()) == 10
