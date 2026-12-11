"""Client x.ai (Grok chat + TTS). Key chỉ nằm ở backend.

Gọi qua `get_ai()` để test có thể thay bằng client giả (dependency override hoặc respx).
"""

import asyncio
import json
import logging
from typing import Any

import httpx

from app.config import get_settings

log = logging.getLogger(__name__)


class AIUnavailable(Exception):
    """Chưa cấu hình XAI_API_KEY hoặc x.ai lỗi sau khi đã thử lại."""


class XAIClient:
    def __init__(self, api_key: str, base_url: str, model: str, transport: httpx.AsyncBaseTransport | None = None):
        self.api_key = api_key
        self.model = model
        self._client = httpx.AsyncClient(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(120, connect=10),
            transport=transport,
        )

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    async def _post(self, path: str, payload: dict, retries: int = 3) -> httpx.Response:
        if not self.enabled:
            raise AIUnavailable("Chưa cấu hình XAI_API_KEY")
        delay = 1.0
        for attempt in range(retries):
            try:
                r = await self._client.post(path, json=payload)
            except httpx.TransportError as e:
                if attempt == retries - 1:
                    raise AIUnavailable(f"Không kết nối được x.ai: {e}") from e
            else:
                if r.status_code < 400:
                    return r
                if r.status_code not in (429, 500, 502, 503) or attempt == retries - 1:
                    raise AIUnavailable(f"x.ai trả lỗi {r.status_code}: {r.text[:300]}")
            await asyncio.sleep(delay)
            delay *= 2
        raise AIUnavailable("x.ai không phản hồi")

    async def chat_json(self, system: str, user: str, schema: dict | None = None, model: str | None = None, temperature: float = 0.4) -> tuple[Any, int]:
        """Trả về (JSON đã parse, tổng token)."""
        payload: dict = {
            "model": model or self.model,
            "temperature": temperature,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        if schema:
            payload["response_format"] = {"type": "json_schema", "json_schema": {"name": "output", "schema": schema}}
        else:
            payload["response_format"] = {"type": "json_object"}
        r = await self._post("/chat/completions", payload)
        data = r.json()
        text = data["choices"][0]["message"]["content"]
        tokens = int((data.get("usage") or {}).get("total_tokens", 0))
        try:
            return json.loads(_strip_fence(text)), tokens
        except json.JSONDecodeError as e:
            raise AIUnavailable(f"AI trả về JSON không hợp lệ: {e}") from e

    async def chat_text(self, system: str, user: str, model: str | None = None) -> tuple[str, int]:
        payload = {
            "model": model or self.model,
            "temperature": 0.3,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        r = await self._post("/chat/completions", payload)
        data = r.json()
        return data["choices"][0]["message"]["content"], int((data.get("usage") or {}).get("total_tokens", 0))

    async def tts(self, text: str, language: str, voice: str) -> bytes:
        r = await self._post(
            "/tts",
            {"text": text, "voice_id": voice, "language": language, "output_format": {"codec": "mp3", "sample_rate": 24000, "bit_rate": 64000}},
        )
        return r.content


def _strip_fence(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        t = t.rsplit("```", 1)[0]
    return t.strip()


_client: XAIClient | None = None


def get_ai() -> XAIClient:
    global _client
    if _client is None:
        s = get_settings()
        _client = XAIClient(s.xai_api_key, s.xai_base_url, s.xai_model)
    return _client


def set_ai(client: XAIClient | None) -> None:
    global _client
    _client = client
