"""Lưu file audio TTS: local (dev) hoặc S3-compatible (Cloudflare R2) ở production.

Audio được sinh 1 lần cho mỗi (ngôn ngữ, giọng, câu) rồi cache vĩnh viễn → phát từ CDN.
"""

import asyncio
import hashlib
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.xai import XAIClient
from app.config import get_settings
from app.models import AiUsage, MediaAsset


def media_key(lang: str, voice: str, text: str) -> str:
    return hashlib.sha1(f"{lang}|{voice}|{text.strip()}".encode()).hexdigest()


async def _put(key: str, data: bytes) -> str:
    s = get_settings()
    if s.storage_backend == "s3":
        import boto3

        def upload():
            client = boto3.client("s3", endpoint_url=s.s3_endpoint_url, aws_access_key_id=s.s3_access_key, aws_secret_access_key=s.s3_secret_key)
            client.put_object(Bucket=s.s3_bucket, Key=f"tts/{key}.mp3", Body=data, ContentType="audio/mpeg", CacheControl="public, max-age=31536000, immutable")

        await asyncio.to_thread(upload)
        return f"{s.s3_public_base_url.rstrip('/')}/tts/{key}.mp3"
    path = Path(s.media_dir) / "tts" / f"{key}.mp3"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return f"/api/media/tts/{key}.mp3"


async def tts_url(db: AsyncSession, ai: XAIClient, lang: str, text: str, user_id: int | None = None) -> str:
    voice = get_settings().xai_tts_voice
    key = media_key(lang, voice, text)
    existing = (await db.execute(select(MediaAsset).where(MediaAsset.key == key))).scalar_one_or_none()
    if existing:
        return existing.url
    audio = await ai.tts(text, lang, voice)
    url = await _put(key, audio)
    db.add(MediaAsset(key=key, lang=lang, voice=voice, text=text, url=url))
    db.add(AiUsage(user_id=user_id, provider="xai", feature="tts", units=len(text), unit="chars"))
    await db.commit()
    return url
