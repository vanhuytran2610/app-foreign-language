"""Cron (Vercel Cron) và điểm nhận việc nền (QStash)."""

import asyncio
import hmac
import json
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import APIRouter, Header, HTTPException, Request
from sqlalchemy import case, delete, func, select

from app.config import get_settings
from app.models import Attempt, ContentFlag, LessonResource, RefreshToken
from app.security import SessionDep
from app.services import queue

router = APIRouter(tags=["system"])


def _check_cron(authorization: str | None) -> None:
    secret = get_settings().cron_secret
    if not secret or not authorization or not hmac.compare_digest(authorization, f"Bearer {secret}"):
        raise HTTPException(401, "Sai CRON_SECRET")


@router.get("/cron/link-check")
async def link_check(db: SessionDep, authorization: str | None = Header(default=None)):
    """Hằng tuần: kiểm tra link tài liệu còn sống; video YouTube còn nhúng được (oEmbed)."""
    _check_cron(authorization)
    rows = (await db.execute(
        select(LessonResource).where(LessonResource.status.in_(("approved", "candidate"))).order_by(LessonResource.last_checked_at.asc().nulls_first()).limit(100)
    )).scalars().all()
    sem = asyncio.Semaphore(10)

    async def check(c: httpx.AsyncClient, r: LessonResource) -> str:
        async with sem:
            try:
                if r.kind == "video":
                    resp = await c.get("https://www.youtube.com/oembed", params={"url": f"https://www.youtube.com/watch?v={r.video_id}", "format": "json"})
                    return "ok" if resp.status_code == 200 else "not_embeddable" if resp.status_code in (401, 403) else "broken"
                resp = await c.head(r.url)
                if resp.status_code in (403, 405):
                    resp = await c.get(r.url)
                return "ok" if resp.status_code < 400 else "broken"
            except httpx.HTTPError:
                return "broken"

    async with httpx.AsyncClient(timeout=10, follow_redirects=True, headers={"User-Agent": "HavoyLinkCheck/1.0"}) as c:
        results = await asyncio.gather(*(check(c, r) for r in rows))
    now, broken = datetime.now(UTC), 0
    for r, st in zip(rows, results):
        if st != "ok" and r.link_status == "ok":
            broken += 1
            db.add(ContentFlag(lesson_id=r.lesson_id, resource_id=r.id, source="link_check", rule=st, severity="warn", message=f"Tài liệu '{r.title or r.url}' không còn truy cập được ({st})"))
        r.link_status, r.last_checked_at = st, now
    await db.commit()
    return {"checked": len(rows), "newly_broken": broken}


@router.get("/cron/content-stats")
async def content_stats(db: SessionDep, authorization: str | None = Header(default=None)):
    """Hằng ngày: bước có tỉ lệ đúng bất thường (<30% hoặc >98% với ≥50 lượt trong 30 ngày) → cờ thống kê."""
    _check_cron(authorization)
    since = datetime.now(UTC) - timedelta(days=30)
    rate = func.avg(case((Attempt.is_correct, 1.0), else_=0.0))
    rows = (await db.execute(
        select(Attempt.lesson_id, Attempt.step_id, func.count(), rate)
        .where(Attempt.created_at >= since, Attempt.is_correct.is_not(None))
        .group_by(Attempt.lesson_id, Attempt.step_id).having(func.count() >= 50).having((rate < 0.3) | (rate > 0.98))
    )).all()
    existing = {(f.lesson_id, f.step_id) for f in (await db.execute(
        select(ContentFlag).where(ContentFlag.source == "stats", ContentFlag.status == "open"))).scalars().all()}
    created = 0
    for lesson_id, step_id, n, r in rows:
        if (lesson_id, step_id) in existing:
            continue
        low = r < 0.3
        db.add(ContentFlag(lesson_id=lesson_id, step_id=step_id, source="stats", rule="low_accuracy" if low else "too_easy", severity="warn",
                           message=f"Tỉ lệ đúng {r:.0%} trên {n} lượt — {'có thể sai đáp án hoặc quá khó' if low else 'có thể quá dễ / lộ đáp án'}",
                           detail={"attempts": n, "rate": round(float(r), 3)}))
        created += 1
    await db.commit()
    return {"flagged": created}


@router.get("/cron/cleanup")
async def cleanup(db: SessionDep, authorization: str | None = Header(default=None)):
    """Hằng ngày: xóa refresh token đã hết hạn hoặc đã thu hồi quá 7 ngày."""
    _check_cron(authorization)
    cutoff = datetime.now(UTC) - timedelta(days=7)
    res = await db.execute(delete(RefreshToken).where((RefreshToken.expires_at < datetime.now(UTC)) | (RefreshToken.revoked_at < cutoff)))
    await db.commit()
    return {"deleted": res.rowcount}


@router.post("/jobs/{name}")
async def run_job(name: str, request: Request, upstash_signature: str | None = Header(default=None)):
    body = await request.body()
    s = get_settings()
    url = f"{s.public_api_url.rstrip('/')}/api/jobs/{name}"
    if not queue.verify_qstash(upstash_signature, body, url):
        raise HTTPException(401, "Chữ ký QStash không hợp lệ")
    if name not in queue._handlers:
        raise HTTPException(404)
    await queue.run(name, json.loads(body))
    return {"ok": True}
