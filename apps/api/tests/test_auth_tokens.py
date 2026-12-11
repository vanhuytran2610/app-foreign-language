"""JWT access + refresh token: hạn dùng, xoay vòng, phát hiện dùng lại, thu hồi, phân quyền user/admin."""

from datetime import UTC, datetime, timedelta

import jwt
import time_machine
from sqlalchemy import func, select

from app.config import get_settings
from app.models import RefreshToken, User
from tests.conftest import make_client


def _claims(c, name: str) -> dict:
    return jwt.decode(c.cookies[name], options={"verify_signature": False})


async def test_login_sets_access_and_refresh_cookies(learner):
    at, rt = _claims(learner, "pg_at_web"), _claims(learner, "pg_rt_web")
    assert at["type"] == "access" and at["aud"] == "web" and at["role"] == "user" and at["iss"] == "polyglot"
    assert rt["type"] == "refresh" and rt["fam"]
    assert at["exp"] - at["iat"] == get_settings().access_minutes * 60
    assert rt["exp"] - rt["iat"] == get_settings().refresh_days * 86400


async def test_access_expires_then_refresh_restores(learner):
    with time_machine.travel(datetime.now(UTC) + timedelta(minutes=get_settings().access_minutes + 1), tick=False):
        assert (await learner.get("/api/auth/me")).status_code == 401
        r = await learner.post("/api/auth/refresh")
        assert r.status_code == 200 and r.json()["role"] == "user"
        assert (await learner.get("/api/auth/me")).status_code == 200


async def test_refresh_rotation_and_reuse_detection(learner, db):
    old_rt = learner.cookies["pg_rt_web"]
    assert (await learner.post("/api/auth/refresh")).status_code == 200
    new_rt = learner.cookies["pg_rt_web"]
    assert new_rt != old_rt
    # Kẻ gian dùng lại refresh token cũ → bị chặn và cả chuỗi bị thu hồi
    learner.cookies.set("pg_rt_web", old_rt, domain="test", path="/api/auth")
    r = await learner.post("/api/auth/refresh")
    assert r.status_code == 401
    learner.cookies.set("pg_rt_web", new_rt, domain="test", path="/api/auth")
    assert (await learner.post("/api/auth/refresh")).status_code == 401
    uid = (await db.execute(select(User.id).where(User.username == "an"))).scalar_one()
    mine = (await db.execute(select(func.count()).select_from(RefreshToken).where(RefreshToken.user_id == uid, RefreshToken.revoked_at.is_(None)))).scalar_one()
    assert mine == 0


async def test_logout_revokes_refresh(learner):
    rt = learner.cookies["pg_rt_web"]
    assert (await learner.post("/api/auth/logout")).status_code == 204
    learner.cookies.set("pg_rt_web", rt, domain="test", path="/api/auth")
    assert (await learner.post("/api/auth/refresh")).status_code == 401


async def test_change_password_kills_other_sessions(app, learner):
    async with make_client(app) as other:
        assert (await other.post("/api/auth/login", json={"username": "an", "password": "matkhau123"})).status_code == 200
        assert (await learner.post("/api/auth/password", json={"current": "matkhau123", "new": "matkhau-moi-456", "confirm": "matkhau-moi-456"})).status_code == 204
        assert (await other.get("/api/auth/me")).status_code == 401
        assert (await other.post("/api/auth/refresh")).status_code == 401
        assert (await learner.get("/api/auth/me")).status_code == 200  # phiên hiện tại được cấp token mới


async def test_bearer_header_supported(app, learner):
    token = learner.cookies["pg_at_web"]
    async with make_client(app) as c:
        assert (await c.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})).status_code == 200
        assert (await c.get("/api/auth/me", headers={"Authorization": "Bearer abc.def.ghi"})).status_code == 401


async def test_tampered_or_wrong_type_token_rejected(app, learner):
    at = _claims(learner, "pg_at_web")
    forged = jwt.encode({**at, "role": "admin"}, "khoa-sai-0123456789-0123456789-xx", algorithm="HS256")
    refresh_as_access = learner.cookies["pg_rt_web"]
    async with make_client(app) as c:
        assert (await c.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"})).status_code == 401
        assert (await c.get("/api/auth/me", headers={"Authorization": f"Bearer {refresh_as_access}"})).status_code == 401


async def test_user_cannot_login_to_admin_app(app, learner):
    async with make_client(app, "admin") as c:
        r = await c.post("/api/auth/login", json={"username": "an", "password": "matkhau123"})
        assert r.status_code == 403
        assert (await c.post("/api/auth/register", json={"username": "xyz", "name": "X", "password": "matkhau123", "confirm_password": "matkhau123"})).status_code == 403


async def test_admin_api_requires_admin_app_token(app, learner):
    assert (await learner.get("/api/admin/overview")).status_code == 403  # role user
    async with make_client(app, "web") as c:  # admin đăng nhập qua web người học → token aud=web
        await c.post("/api/auth/login", json={"username": "admin", "password": "admin12345"})
        assert (await c.get("/api/admin/overview")).status_code == 403
    async with make_client(app, "admin") as c:
        await c.post("/api/auth/login", json={"username": "admin", "password": "admin12345"})
        assert (await c.get("/api/admin/overview")).status_code == 200
        web_token = learner.cookies["pg_at_web"]  # token aud=web không dùng được cho web admin
        assert (await c.get("/api/auth/me", headers={"Authorization": f"Bearer {web_token}"})).status_code == 401


async def test_web_and_admin_sessions_are_separate(app):
    async with make_client(app, "admin") as c:
        await c.post("/api/auth/login", json={"username": "admin", "password": "admin12345"})
        assert "pg_at_admin" in c.cookies and "pg_at_web" not in c.cookies


async def test_role_change_takes_effect_immediately(admin, learner, db):
    uid = (await learner.get("/api/auth/me")).json()["id"]
    assert (await admin.patch(f"/api/admin/users/{uid}/role", json={"role": "admin"})).status_code == 200
    assert (await learner.get("/api/auth/me")).status_code == 401  # token cũ mang role cũ bị thu hồi
    assert (await admin.patch(f"/api/admin/users/{uid}/role", json={"role": "editor"})).status_code == 422


async def test_logout_all(app, learner):
    async with make_client(app) as other:
        await other.post("/api/auth/login", json={"username": "an", "password": "matkhau123"})
        assert len((await learner.get("/api/auth/sessions")).json()) == 2
        assert (await learner.post("/api/auth/logout-all")).status_code == 204
        assert (await other.get("/api/auth/me")).status_code == 401
        assert (await other.post("/api/auth/refresh")).status_code == 401


async def test_cleanup_cron_removes_expired_tokens(anon, learner, db):
    await learner.post("/api/auth/logout")
    with time_machine.travel(datetime.now(UTC) + timedelta(days=8), tick=False):
        r = await anon.get("/api/cron/cleanup", headers={"Authorization": "Bearer test-cron-secret"})
    assert r.json()["deleted"] >= 1


# ---------------- Đăng ký / đăng nhập bằng username ----------------
REG = {"username": "minh.nguyen", "name": "Minh", "password": "matkhau123", "confirm_password": "matkhau123"}


async def test_register_requires_matching_confirm_password(anon):
    r = await anon.post("/api/auth/register", json={**REG, "confirm_password": "khac-nhau-1"})
    assert r.status_code == 422 and "không khớp" in r.text
    assert (await anon.post("/api/auth/register", json=REG)).status_code == 201


async def test_username_rules(anon):
    for bad in ["ab", "co dau cach", "tên", ".minh", "minh.", "a..b", "x" * 31, "an@example.com"]:
        assert (await anon.post("/api/auth/register", json={**REG, "username": bad})).status_code == 422, bad


async def test_username_case_insensitive_and_unique(app, anon):
    r = await anon.post("/api/auth/register", json={**REG, "username": "Minh_Nguyen"})
    assert r.status_code == 201 and r.json()["username"] == "minh_nguyen"
    assert (await anon.post("/api/auth/register", json={**REG, "username": "MINH_NGUYEN"})).status_code == 409
    async with make_client(app) as c:
        assert (await c.post("/api/auth/login", json={"username": "MINH_nguyen", "password": "matkhau123"})).status_code == 200


async def test_change_password_requires_confirm(learner):
    r = await learner.post("/api/auth/password", json={"current": "matkhau123", "new": "matkhau-moi-456", "confirm": "khac"})
    assert r.status_code == 422
