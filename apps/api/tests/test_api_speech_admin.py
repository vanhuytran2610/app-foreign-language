import copy

import httpx
from sqlalchemy import func, select

from app.config import get_settings
from app.models import AiJob, ContentFlag, Lesson, LessonResource, SpeechAttempt, UserDailyStats
from app.seed import lessons_zh
from app.services import speech
from tests.conftest import FakeXAI, lesson_id, wav_bytes


# ---------------- Phát âm ----------------
async def test_speech_mock_provider(learner, db):
    lid = await lesson_id(learner)
    files = {"audio": ("a.wav", wav_bytes(1.2), "audio/wav")}
    r = await learner.post("/api/speech/assess", data={"lesson_id": lid, "step_id": "p1", "duration_ms": 1200}, files=files)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["provider"] == "mock" and 0 <= body["overall"] <= 100 and body["feedback_vi"]
    assert [w["word"] for w in body["words"]] == ["护", "照"]
    sa = (await db.execute(select(SpeechAttempt))).scalar_one()
    assert sa.reference_text == "护照"  # lấy từ DB, không phải từ client
    assert (await db.execute(select(UserDailyStats.attempts).where(UserDailyStats.skill == "pronunciation"))).scalar_one() == 1


async def test_speech_rejects_bad_input(learner, monkeypatch):
    lid = await lesson_id(learner)
    post = lambda step, data: learner.post("/api/speech/assess", data={"lesson_id": lid, "step_id": step}, files={"audio": ("a.wav", data, "audio/wav")})  # noqa: E731
    assert (await post("t1", wav_bytes())).status_code == 400  # không phải bước phát âm
    assert (await post("p1", b"not a wav")).status_code == 422
    assert (await post("p1", wav_bytes(0.1))).status_code == 422
    monkeypatch.setattr(get_settings(), "max_audio_bytes", 1000)
    assert (await post("p1", wav_bytes())).status_code == 413


async def test_azure_response_parsing_and_feedback():
    data = {"RecognitionStatus": "Success", "NBest": [{"Display": "请出示您的护照。", "PronunciationAssessment": {"AccuracyScore": 72, "FluencyScore": 55, "CompletenessScore": 100, "PronScore": 70},
            "Words": [{"Word": "请", "PronunciationAssessment": {"AccuracyScore": 95, "ErrorType": "None"}},
                      {"Word": "护照", "PronunciationAssessment": {"AccuracyScore": 41, "ErrorType": "Mispronunciation"}}]}]}
    a = speech.parse_azure(data, "zh-CN")
    assert a.overall == 70 and a.words[1].error == "Mispronunciation"
    assert "护照" in a.feedback_vi and "thanh điệu" in a.feedback_vi


async def test_azure_call_shape(monkeypatch):
    seen = {}

    def handler(req: httpx.Request):
        seen.update(url=str(req.url), headers=dict(req.headers))
        return httpx.Response(200, json={"RecognitionStatus": "Success", "NBest": [{"AccuracyScore": 90, "FluencyScore": 90, "CompletenessScore": 100, "PronScore": 91, "Words": []}]})

    monkeypatch.setattr(get_settings(), "azure_speech_key", "k")
    a = await speech.assess(wav_bytes(), "hello", "en-US", transport=httpx.MockTransport(handler))
    assert a.provider == "azure" and a.overall == 91
    assert "language=en-US" in seen["url"] and "pronunciation-assessment" in seen["headers"]


async def test_explain_uses_ai_once(learner):
    fake = FakeXAI().install()
    lid = await lesson_id(learner)
    sid = (await learner.post("/api/speech/assess", data={"lesson_id": lid, "step_id": "ps1"}, files={"audio": ("a.wav", wav_bytes(), "audio/wav")})).json()["id"]
    assert len(fake.calls) == 0  # chấm phát âm không gọi Grok
    for _ in range(2):
        assert (await learner.post(f"/api/speech/{sid}/explain")).json()["text"] == "Giải thích phát âm"
    assert len(fake.calls) == 1  # lần 2 lấy từ cache


# ---------------- Admin: bài học & kiểm duyệt ----------------
async def test_admin_save_validate_publish(admin, db):
    lid = await lesson_id(admin)
    lesson = (await admin.get(f"/api/admin/lessons/{lid}")).json()
    content = copy.deepcopy(lesson["content"])
    payload = {"title": lesson["title"], "objectives_vi": "", "est_minutes": 12, "content": content, "version": lesson["version"]}

    bad = copy.deepcopy(payload)
    bad["content"]["steps"][7]["answer"] = 99
    r = await admin.put(f"/api/admin/lessons/{lid}", json=bad)
    assert r.status_code == 422 and r.json()["detail"]["errors"]

    content["steps"][0]["reading"] = "hǔzhào"  # sai pinyin → cờ error
    r = await admin.put(f"/api/admin/lessons/{lid}", json=payload)
    assert r.status_code == 200 and r.json()["status"] == "review"
    assert any(f["rule"] == "reading_mismatch" for f in r.json()["flags"])
    assert (await admin.put(f"/api/admin/lessons/{lid}", json=payload)).status_code == 409  # version cũ

    r = await admin.post(f"/api/admin/lessons/{lid}/status", json={"status": "published"})
    assert r.status_code == 409 and "lỗi" in r.json()["detail"]

    content["steps"][0]["reading"] = "hùzhào"
    payload["version"] = lesson["version"] + 1
    assert (await admin.put(f"/api/admin/lessons/{lid}", json=payload)).status_code == 200
    assert (await admin.post(f"/api/admin/lessons/{lid}/status", json={"status": "published"})).status_code == 200
    assert (await db.get(Lesson, lid)).version == lesson["version"] + 2


async def test_flags_queue(admin, learner):
    lid = await lesson_id(learner)
    await learner.post("/api/feedback", json={"type": "content_error", "message": "Câu này dịch chưa đúng", "lesson_id": lid, "step_id": "v2"})
    flags = (await admin.get("/api/admin/flags", params={"source": "user_report"})).json()
    assert len(flags) == 1 and flags[0]["course_title"]
    assert (await admin.patch(f"/api/admin/flags/{flags[0]['id']}", json={"status": "dismissed"})).json()["status"] == "dismissed"
    assert (await admin.get("/api/admin/flags", params={"source": "user_report"})).json() == []


async def test_resources(admin, db):
    lid = await lesson_id(admin)
    r = await admin.post(f"/api/admin/lessons/{lid}/resources", json={"kind": "video", "url": "https://youtu.be/dQw4w9WgXcQ?t=5", "title": "Video"})
    assert r.status_code == 201 and r.json()["video_id"] == "dQw4w9WgXcQ"
    assert (await admin.post(f"/api/admin/lessons/{lid}/resources", json={"kind": "video", "url": "https://vimeo.com/1"})).status_code == 422
    art = await admin.post(f"/api/admin/lessons/{lid}/resources", json={"kind": "article", "url": "https://unknown-news.example/a", "title": "Bài báo",
                                                                        "excerpt": "酒店前台请客人出示护照，然后给客人房卡。"})
    body = art.json()
    assert set(body["vocab_hits"]) == {"护照", "房卡"} and body["coverage"] == 0.4
    rules = (await db.execute(select(ContentFlag.rule).where(ContentFlag.resource_id == body["id"]))).scalars().all()
    assert "source_not_allowlisted" in rules
    ok = await admin.post(f"/api/admin/lessons/{lid}/resources", json={"kind": "article", "url": "https://www.bbc.com/zhongwen/x", "title": "BBC"})
    assert not (await db.execute(select(ContentFlag).where(ContentFlag.resource_id == ok.json()["id"]))).scalars().all()

    await admin.patch(f"/api/admin/resources/{body['id']}", json={"status": "approved"})
    FakeXAI().install()
    q = await admin.post(f"/api/admin/resources/{body['id']}/questions")
    assert q.status_code == 200 and q.json()["step"]["type"] == "real_world" and q.json()["status"] == "review"

    lesson = await db.get(Lesson, lid)
    lesson.status = "published"
    await db.commit()
    learner_view = (await admin.get(f"/api/lessons/{lid}")).json()
    assert [x["id"] for x in learner_view["resources"]] == [body["id"]]  # chỉ tài liệu đã duyệt


async def test_admin_users_and_feedback(admin, learner):
    await learner.post("/api/feedback", json={"type": "feature", "message": "Thêm chế độ tối", "rating": 5})
    users = (await admin.get("/api/admin/users", params={"q": "an"})).json()
    assert users["total"] == 1
    detail = (await admin.get(f"/api/admin/users/{users['items'][0]['id']}")).json()
    assert detail["weekly"]["skills"]
    fb = (await admin.get("/api/admin/feedback", params={"status": "new"})).json()
    assert fb["counts"]["new"] == 1 and fb["items"][0]["user"]["username"] == "an"
    r = await admin.patch(f"/api/admin/feedback/{fb['items'][0]['id']}", json={"status": "resolved", "reply": "Đã ghi nhận"})
    assert r.json()["status"] == "resolved"
    assert (await learner.get("/api/feedback/mine")).json()[0]["reply"] == "Đã ghi nhận"
    ov = (await admin.get("/api/admin/overview")).json()
    assert ov["learners"] == 1 and ov["lessons_published"] == 6


# ---------------- AI tạo bài ----------------
async def test_generate_requires_key(admin):
    lv = (await admin.get("/api/admin/courses/1")).json()["levels"][1]["id"]
    assert (await admin.post("/api/admin/ai/generate", json={"level_id": lv, "count": 2})).status_code == 503


async def test_generate_level_end_to_end(admin, db):
    steps = copy.deepcopy(lessons_zh.HOTEL_CHECKIN["steps"])
    fake = FakeXAI(lesson_steps=steps, review_issues=[{"step_id": "v2", "severity": "warn", "message": "Ví dụ hơi khó"}], broken_first=True).install()
    course = next(c for c in (await admin.get("/api/admin/courses")).json() if c["slug"] == "zh-hotel")
    level = (await admin.get(f"/api/admin/courses/{course['id']}")).json()["levels"][1]
    r = await admin.post("/api/admin/ai/generate", json={"level_id": level["id"], "count": 3, "hint": "buồng phòng"})
    assert r.status_code == 202
    job = (await admin.get(f"/api/admin/ai/jobs/{r.json()['id']}")).json()
    assert job["status"] == "done" and job["done"] == 3 and job["failed"] == 0 and job["flag_count"] == 3
    assert len(job["lessons"]) == 3 and {x["status"] for x in job["lessons"]} == {"review"}
    # 1 dàn ý + 3 × (sinh lỗi + sửa + review)
    assert len(fake.calls) == 1 + 3 * 3
    ai_flags = (await db.execute(select(func.count()).select_from(ContentFlag).where(ContentFlag.source == "ai_review"))).scalar_one()
    assert ai_flags == 3
    # bài AI chưa duyệt → học viên không thấy
    assert (await admin.get("/api/courses/zh-hotel")).json()["levels"][1]["lessons"] == []
    assert (await db.execute(select(AiJob.total))).scalar_one() == 3


# ---------------- Cron ----------------
async def test_cron_requires_secret_and_flags_stats(anon, learner, db):
    assert (await anon.get("/api/cron/content-stats")).status_code == 401
    lid = await lesson_id(learner)
    from app.models import Attempt

    uid = (await learner.get("/api/auth/me")).json()["id"]
    db.add_all([Attempt(user_id=uid, lesson_id=lid, step_id="l1", type="listen_choose", skill="vocab", is_correct=False, score=0) for _ in range(50)])
    await db.commit()
    r = await anon.get("/api/cron/content-stats", headers={"Authorization": "Bearer test-cron-secret"})
    assert r.json() == {"flagged": 1}
    r = await anon.get("/api/cron/content-stats", headers={"Authorization": "Bearer test-cron-secret"})
    assert r.json() == {"flagged": 0}  # không tạo trùng


async def test_qstash_endpoint_rejects_unsigned(anon):
    assert (await anon.post("/api/jobs/generate-lesson", json={"job_id": 1})).status_code == 401


# ---------------- Hiệu năng: ngân sách truy vấn ----------------
async def test_progress_query_budget(learner):
    from sqlalchemy import event

    from app.db import get_engine

    count = {"n": 0}

    def on_exec(*_):
        count["n"] += 1

    eng = get_engine().sync_engine
    event.listen(eng, "before_cursor_execute", on_exec)
    try:
        await learner.get("/api/me/progress")
    finally:
        event.remove(eng, "before_cursor_execute", on_exec)
    assert count["n"] <= 12, f"/me/progress dùng {count['n']} truy vấn"


# ---------------- Chấm phát âm bằng x.ai STT ----------------
def test_compare_detects_tone_homophone_omission():
    # 情 qíng vs 请 qǐng: sai thanh; 事 shì vs 示 shì: đồng âm cùng thanh → đúng; thiếu 的; 狐 hú vs 护 hù: sai thanh
    ws = speech.compare("请出示您的护照。", "情出事您狐照", "zh-CN")
    errs = {w.word: w.error for w in ws}
    assert errs == {"请": "Tone", "出": "None", "示": "None", "您": "None", "的": "Omission", "护": "Tone", "照": "None"}


def test_compare_english_words():
    ws = speech.compare("May I see your passport, please?", "may I see you passport please", "en-US")
    assert [w.error for w in ws] == ["None", "None", "None", "Mispronunciation", "None", "None"]


async def test_xai_provider_end_to_end(learner, monkeypatch):
    seen = {}

    def handler(req: httpx.Request):
        seen["path"], seen["body"] = req.url.path, req.content
        return httpx.Response(200, json={"text": "请出示您的户照。", "language": "zh", "duration": 1.6,
                                         "words": [{"text": "请", "start": 0, "end": 0.2}, {"text": "出示", "start": 0.25, "end": 0.6}]})

    monkeypatch.setattr(get_settings(), "xai_api_key", "k")
    monkeypatch.setattr(get_settings(), "pron_provider", "xai")
    a = await speech.assess(wav_bytes(), "请出示您的护照。", "zh-CN", transport=httpx.MockTransport(handler))
    assert seen["path"] == "/v1/stt" and b'name="language"' in seen["body"] and b"zh" in seen["body"]
    assert a.provider == "xai" and a.recognized == "请出示您的户照。"
    assert all(w.error == "None" for w in a.words)  # 户/护 đồng âm hù → không bắt lỗi
    assert a.overall >= 90
