"""Hàng đợi việc nền.

- Production: Upstash QStash gọi lại `POST /api/jobs/...` (mỗi việc < 300 s, tự thử lại khi lỗi).
- Dev: chạy ngay trong tiến trình (asyncio task). Test: chạy tuần tự (await) để kiểm tra được.
"""

import asyncio
import base64
import hashlib
import json
import logging
from collections.abc import Awaitable, Callable

import httpx
import jwt

from app.config import get_settings

log = logging.getLogger(__name__)
_tasks: set[asyncio.Task] = set()
_handlers: dict[str, Callable[[dict], Awaitable[None]]] = {}


def handler(name: str):
    def deco(fn):
        _handlers[name] = fn
        return fn

    return deco


async def run(name: str, body: dict) -> None:
    await _handlers[name](body)


async def enqueue(name: str, body: dict) -> None:
    s = get_settings()
    if s.qstash_token:
        target = f"{s.public_api_url.rstrip('/')}/api/jobs/{name}"
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(
                f"{s.qstash_url}/v2/publish/{target}",
                headers={"Authorization": f"Bearer {s.qstash_token}", "Content-Type": "application/json", "Upstash-Retries": "2"},
                content=json.dumps(body),
            )
            r.raise_for_status()
        return
    if s.env == "test":
        await run(name, body)
        return

    async def _bg():
        try:
            await run(name, body)
        except Exception:  # noqa: BLE001
            log.exception("Việc nền %s lỗi", name)

    t = asyncio.create_task(_bg())
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)


def verify_qstash(signature: str | None, body: bytes, url: str) -> bool:
    s = get_settings()
    if not signature:
        return False
    for key in filter(None, [s.qstash_current_signing_key, s.qstash_next_signing_key]):
        try:
            claims = jwt.decode(signature, key, algorithms=["HS256"], issuer="Upstash", options={"verify_aud": False})
        except jwt.PyJWTError:
            continue
        digest = base64.urlsafe_b64encode(hashlib.sha256(body).digest()).decode().rstrip("=")
        if claims.get("body", "").rstrip("=") == digest and claims.get("sub", url) == url:
            return True
    return False
