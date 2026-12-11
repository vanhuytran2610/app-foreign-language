# Thiết kế kiểm thử (pytest) — API FastAPI

Mục tiêu:
1. Logic chấm bài và thống kê **đúng tuyệt đối**.
2. **Nội dung bài học hợp lệ** trước khi xuất bản.
3. Gọi dịch vụ ngoài (x.ai, Azure, YouTube) **không làm test chậm hoặc tốn tiền**.
4. Bắt được lỗi chậm (N+1 query, endpoint vượt ngân sách thời gian).

## 1. Cấu trúc

```
apps/api/tests/
  conftest.py                 app, DB, client, factory, provider giả
  unit/
    test_grading.py           chấm trắc nghiệm, ghép cặp, sắp xếp, chính tả (chuẩn hóa pinyin)
    test_normalize.py         bỏ dấu, dấu câu, khoảng trắng; NFC/NFD; chữ phồn thể/giản thể
    test_pron_feedback.py     kết quả Azure → nhận xét tiếng Việt bằng luật
    test_stats_week.py        tuần này/tuần trước, % thay đổi, ranh giới tuần theo giờ Việt Nam
    test_srs.py               lịch ôn FSRS
    test_coverage.py          độ phủ từ vựng của tài liệu (jieba / tiếng Hàn / tiếng Anh)
  content/
    test_schemas.py           mỗi dạng bài: dữ liệu hợp lệ và không hợp lệ
    test_validators.py        pinyin khớp chữ Hán, đúng 1 đáp án, hoán vị arrange, từ ngoài danh sách cấp
    test_seed_content.py      chạy toàn bộ validator trên nội dung seed / đã xuất bản
  api/
    test_catalog.py  test_lessons.py  test_attempts.py  test_progress.py
    test_feedback.py test_admin_auth.py  test_admin_stats.py  test_resources.py
    test_speech.py            upload WAV → Azure giả → điểm + nhận xét; file quá lớn/sai định dạng → 4xx
    test_jobs_cron.py         chữ ký QStash, CRON_SECRET, chạy lại job không tạo dữ liệu trùng
  ai/
    test_xai_adapter.py       dùng respx giả lập HTTP: timeout, 429 có retry, JSON sai schema bị loại
    test_azure_adapter.py     ánh xạ kết quả Azure → model nội bộ
    test_generation_golden.py dùng bộ "đáp án vàng" (đánh dấu @live, không chạy ở CI thường)
  perf/
    test_query_budget.py      số query SQL tối đa mỗi endpoint
    test_latency_budget.py    thời gian xử lý trong app (không tính mạng) dưới ngưỡng
    bench_grading.py          pytest-benchmark
```

## 2. Fixture chính (`conftest.py`)

```python
import pytest, respx
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from testcontainers.postgres import PostgresContainer

from app.main import app
from app.db import get_session
from app.ai import providers

@pytest.fixture(scope="session")
def pg_url():
    # Postgres thật (có pgvector) chạy trong Docker; CI có thể dùng 1 nhánh Neon tạm thay thế
    with PostgresContainer("pgvector/pgvector:pg16") as pg:
        url = pg.get_connection_url().replace("psycopg2", "asyncpg")
        run_alembic_upgrade(url)            # schema giống hệt production
        yield url

@pytest.fixture
async def session(pg_url):
    engine = create_async_engine(pg_url)
    async with engine.connect() as conn:
        trans = await conn.begin()          # mỗi test chạy trong 1 transaction rồi rollback → nhanh, cô lập
        maker = async_sessionmaker(bind=conn, expire_on_commit=False,
                                   join_transaction_mode="create_savepoint")
        async with maker() as s:
            yield s
        await trans.rollback()
    await engine.dispose()

@pytest.fixture
async def client(session):
    app.dependency_overrides[get_session] = lambda: session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        yield c
    app.dependency_overrides.clear()

@pytest.fixture
def fake_ai(monkeypatch):
    """Provider giả: trả kết quả cố định, ghi lại các lần gọi. Không tốn tiền, không cần mạng."""
    fake = providers.FakeProviders()
    monkeypatch.setattr(providers, "get", lambda: fake)
    return fake

@pytest.fixture
def learner(session):  return make_user(session, role="user")
@pytest.fixture
def admin(session):    return make_user(session, role="admin")
```

Mặc định **chặn mọi kết nối mạng thật** (`pytest-socket`: `--disable-socket --allow-hosts=127.0.0.1,localhost`). Test `@pytest.mark.live` mới được gọi x.ai/Azure thật.

## 3. Ví dụ test

```python
# unit/test_grading.py
import pytest
from app.learning.grading import grade_dictation, grade_arrange

@pytest.mark.parametrize("typed, ok", [
    ("fangka", True), ("fáng kǎ", True), ("FANG KA", True), ("房卡", True),
    ("fangk", False), ("", False),
])
def test_dictation_zh(typed, ok):
    assert grade_dictation(typed, answers=["fangka", "房卡"], lang="zh") is ok

def test_arrange_requires_exact_order():
    assert grade_arrange([1, 3, 0, 2], key=[1, 3, 0, 2])
    assert not grade_arrange([3, 1, 0, 2], key=[1, 3, 0, 2])
```

```python
# content/test_validators.py
from app.validation import validate_step

def test_pinyin_mismatch_is_flagged():
    step = {"type": "vocab_card", "term": "房卡", "reading": "fángkā", "meaning_vi": "thẻ phòng"}
    flags = validate_step(step, lang="zh")
    assert any(f.rule == "reading_mismatch" and f.severity == "error" for f in flags)

def test_mcq_must_have_exactly_one_answer():
    step = {"type": "situation_choice", "options": ["A", "A"], "answer": 0}
    assert {f.rule for f in validate_step(step, lang="en")} >= {"duplicate_options"}
```

```python
# content/test_seed_content.py — chạy validator trên toàn bộ nội dung seed
import pytest
from app.validation import validate_lesson
from tests.data import iter_seed_lessons

@pytest.mark.parametrize("lesson", list(iter_seed_lessons()), ids=lambda l: l["slug"])
def test_seed_lesson_has_no_errors(lesson):
    errors = [f for f in validate_lesson(lesson) if f.severity == "error"]
    assert not errors, errors
```

```python
# api/test_progress.py
async def test_weekly_stats_compare_with_last_week(client, learner, freeze_time):
    freeze_time("2026-12-07T10:00:00+07:00")             # tuần trước
    await post_attempts(client, learner, skill="vocab", n=10, correct=6)
    freeze_time("2026-12-10T10:00:00+07:00")             # tuần này
    await post_attempts(client, learner, skill="vocab", n=20, correct=18)

    r = await client.get("/api/me/stats/weekly", headers=auth(learner))
    v = r.json()["skills"]["vocab"]
    assert v == {"attempts": 20, "accuracy": 0.9, "prev_attempts": 10, "prev_accuracy": 0.6, "delta_attempts_pct": 100.0}
```

```python
# api/test_feedback.py
async def test_content_error_feedback_creates_flag(client, learner, session, lesson_step):
    r = await client.post("/api/feedback", headers=auth(learner), json={
        "type": "content_error", "message": "Pinyin sai thanh", "step_id": lesson_step.id})
    assert r.status_code == 201
    assert await count_flags(session, target_id=lesson_step.id, source="user_report") == 1

async def test_learner_cannot_read_admin_feedback(client, learner):
    assert (await client.get("/api/admin/feedback", headers=auth(learner))).status_code == 403
```

```python
# api/test_speech.py
async def test_pron_assess_returns_scores(client, learner, fake_ai, wav_2s):
    fake_ai.azure.next_result = azure_result(accuracy=85, words=[("理", 52, "Mispronunciation")])
    r = await client.post("/api/speech/assess", headers=auth(learner),
                          files={"audio": ("a.wav", wav_2s, "audio/wav")}, data={"step_id": "s10"})
    body = r.json()
    assert body["overall"] > 0 and body["words"][0]["score"] == 52
    assert "理" in body["feedback_vi"]                      # nhận xét bằng luật nhắc đúng âm tiết sai
    assert fake_ai.grok.calls == 0                           # không gọi LLM trong luồng chấm

async def test_pron_rejects_large_upload(client, learner):
    r = await client.post("/api/speech/assess", headers=auth(learner),
                          files={"audio": ("a.wav", b"0" * 5_000_000, "audio/wav")}, data={"step_id": "s10"})
    assert r.status_code == 413
```

```python
# perf/test_query_budget.py
import pytest
@pytest.mark.parametrize("path, max_queries", [
    ("/api/courses", 2), ("/api/lessons/zh-hotel-2-5", 3),
    ("/api/me/stats/weekly", 2), ("/api/admin/feedback?status=new", 3),
])
async def test_query_budget(client, learner_admin, count_queries, path, max_queries):
    with count_queries() as q:                                 # đếm query bằng event before_cursor_execute
        await client.get(path, headers=auth(learner_admin))
    assert q.count <= max_queries
```

## 4. Chạy test

| Lệnh | Khi nào | Thời gian mục tiêu |
|---|---|---|
| `pytest -m "not live and not perf"` | Mỗi lần commit / pull request (GitHub Actions) | < 60 s |
| `pytest -m perf` | Pull request đụng vào truy vấn hoặc thống kê | < 2 phút |
| `pytest -m live` | Thủ công hoặc hằng đêm, có key thật, giới hạn ngân sách | Vài phút |
| `pytest tests/content` | Trước khi xuất bản nội dung (được gọi cả từ nút "Xuất bản" của admin) | Theo số bài |

Plugin: `pytest-asyncio`, `httpx`, `respx`, `testcontainers`, `pytest-socket`, `time-machine`, `factory-boy`, `pytest-benchmark`, `pytest-cov`, `hypothesis` (test kiểu property cho hàm chuẩn hóa và chấm bài).

Độ phủ (coverage) mục tiêu: **≥ 90%** cho `app/learning`, `app/validation`, `app/stats`; **≥ 80%** cho toàn bộ API.

## 5. Kiểm thử chất lượng AI ("đáp án vàng")

- Khoảng **50 bài viết tay đã kiểm chứng** (đủ 3 ngôn ngữ, 5 lĩnh vực) làm chuẩn so sánh.
- Mỗi lần đổi prompt hoặc model: sinh lại các bài tương ứng, rồi đo:
  - Tỷ lệ qua validator lớp 1–2 (yêu cầu ≥ 98%).
  - Tỷ lệ bị kiểm tra chéo gắn cờ.
  - Tỷ lệ từ nằm đúng cấp.
  - Tỷ lệ khớp khi kiểm tra vòng audio.
- Kết quả lưu vào `tests/reports/`. Chỉ đổi prompt hoặc model nếu không có chỉ số nào giảm.

## 6. Ngoài pytest

- **Tải** (k6 hoặc Locust) chạy với bản Preview trên Vercel: 100 người dùng đồng thời mở bài và lưu kết quả; mục tiêu p95 < 300 ms khi function đang ấm.
- **Frontend**: Vitest + Testing Library cho từng component dạng bài; Playwright cho luồng chính (học 1 bài, gửi góp ý, admin duyệt nội dung).
