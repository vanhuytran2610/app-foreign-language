"""Hạ tầng test.

- Postgres thật: TEST_DATABASE_URL nếu có, không thì testcontainers (postgres:16-alpine). Schema dựng bằng Alembic
  (đồng thời kiểm tra migration chạy được).
- Mỗi test: TRUNCATE + seed lại dữ liệu gốc → test độc lập, chạy theo thứ tự nào cũng được.
- Không gọi mạng thật: x.ai và Azure được thay bằng httpx.MockTransport.
"""

import io
import json
import math
import os
import struct
import subprocess
import sys
import wave
from pathlib import Path

import httpx
import pytest

API_DIR = Path(__file__).resolve().parents[1]


def _start_db() -> tuple[str, object | None]:
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        return url, None
    try:
        from testcontainers.community.postgres import PostgresContainer
    except ImportError:
        from testcontainers.postgres import PostgresContainer

    pg = PostgresContainer("postgres:16-alpine", driver="asyncpg")
    pg.start()
    return pg.get_connection_url(), pg


_DB_URL, _CONTAINER = _start_db()
os.environ.update({
    "ENV": "test", "DATABASE_URL": _DB_URL, "XAI_API_KEY": "", "AZURE_SPEECH_KEY": "", "QSTASH_TOKEN": "",
    "CRON_SECRET": "test-cron-secret", "JWT_SECRET": "test-secret-0123456789-abcdefghijklmnop", "ADMIN_USERNAME": "admin", "ADMIN_PASSWORD": "admin12345",
    "MEDIA_DIR": str(API_DIR / ".pytest_media"),
})
subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=API_DIR, check=True, env=os.environ.copy())

from sqlalchemy import text  # noqa: E402

from app import db as app_db  # noqa: E402
from app.ai.xai import XAIClient, set_ai  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Base  # noqa: E402
from app.seed.run import seed_base  # noqa: E402

get_settings.cache_clear()


def pytest_sessionfinish(session, exitstatus):
    if _CONTAINER is not None:
        _CONTAINER.stop()


@pytest.fixture(autouse=True)
async def clean_db():
    async with app_db.session_maker()() as s:
        tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
        await s.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
        await s.commit()
        await seed_base(s)
    set_ai(XAIClient("", "https://api.x.ai/v1", "test-model"))
    yield
    set_ai(None)


@pytest.fixture
async def db():
    async with app_db.session_maker()() as s:
        yield s


@pytest.fixture
def app():
    return create_app()


def make_client(app, client: str = "web") -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test",
                             headers={"X-Requested-With": "XMLHttpRequest", "X-Client": client})


@pytest.fixture
async def anon(app):
    async with make_client(app) as c:
        yield c


@pytest.fixture
async def learner(app):
    async with make_client(app) as c:
        r = await c.post("/api/auth/register", json={"username": "an", "name": "An", "password": "matkhau123", "confirm_password": "matkhau123"})
        assert r.status_code == 201, r.text
        yield c


@pytest.fixture
async def admin(app):
    async with make_client(app, "admin") as c:
        r = await c.post("/api/auth/login", json={"username": "admin", "password": "admin12345"})
        assert r.status_code == 200, r.text
        yield c


async def lesson_id(c: httpx.AsyncClient, slug: str = "zh-hotel") -> int:
    r = await c.get(f"/api/courses/{slug}")
    return r.json()["levels"][0]["lessons"][0]["id"]


def wav_bytes(seconds: float = 1.0, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = b"".join(struct.pack("<h", int(3000 * math.sin(i / 8))) for i in range(int(seconds * rate)))
        w.writeframes(frames)
    return buf.getvalue()


class FakeXAI:
    """Giả lập x.ai: trả lời theo nội dung prompt. Ghi lại các request để test kiểm tra."""

    def __init__(self, lesson_steps: list[dict] | None = None, review_issues: list[dict] | None = None, broken_first: bool = False):
        self.calls: list[dict] = []
        self.lesson_steps = lesson_steps
        self.review_issues = review_issues or []
        self.broken_first = broken_first

    def handler(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/tts"):
            self.calls.append({"path": "tts", "body": json.loads(request.content)})
            return httpx.Response(200, content=b"ID3fake-mp3", headers={"content-type": "audio/mpeg"})
        body = json.loads(request.content)
        self.calls.append({"path": "chat", "body": body})
        user = body["messages"][-1]["content"]
        if "Đề xuất" in user:
            out = {"lessons": [{"title": f"Bài AI {i}", "objectives_vi": "Mục tiêu", "situation": "Tình huống"} for i in range(1, 4)]}
        elif "Bài học:" in user and "issues" in user:
            out = {"issues": self.review_issues}
        elif "Soạn bài học" in user:
            if self.broken_first and "JSON vừa rồi có lỗi" not in user:
                out = {"steps": [{"id": "x", "type": "vocab_card"}]}
            else:
                out = {"steps": self.lesson_steps}
        elif "câu hỏi đọc hiểu" in user:
            out = {"intro_vi": "Đọc trích đoạn", "questions": [{"q": "Câu hỏi?", "options": ["A", "B"], "answer": 0}]}
        else:
            return httpx.Response(200, json={"choices": [{"message": {"content": "Giải thích phát âm"}}], "usage": {"total_tokens": 10}})
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(out, ensure_ascii=False)}}], "usage": {"total_tokens": 100}})

    def install(self) -> "FakeXAI":
        set_ai(XAIClient("fake-key", "https://api.x.ai/v1", "test-model", transport=httpx.MockTransport(self.handler)))
        return self
