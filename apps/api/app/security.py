"""Xác thực bằng JWT access token + refresh token; phân quyền theo 2 vai trò `user` | `admin` và theo ứng dụng.

Access token (JWT HS256, 15 phút)
    claims: iss, aud (web|admin), sub, role, v (token_version), type=access, jti, iat, exp.
    Gửi qua cookie httpOnly `pg_at_<client>` (path /api) hoặc header `Authorization: Bearer`.
    Server kiểm tra chữ ký + hạn + `v` khớp users.token_version → đổi mật khẩu/đổi quyền là token cũ chết ngay.

Refresh token (JWT HS256, 30 ngày)
    Cookie httpOnly `pg_rt_<client>`, path /api/auth (không gửi kèm request khác). Mỗi token có 1 dòng trong
    refresh_tokens. POST /api/auth/refresh xoay vòng: thu hồi token cũ, cấp cặp mới. Dùng lại token đã thu hồi
    (dấu hiệu bị đánh cắp) → thu hồi cả chuỗi (family) → phải đăng nhập lại.

Tách web học viên / web admin
    Client gửi header `X-Client: web|admin`; cookie và `aud` tách riêng nên đăng nhập admin không ghi đè phiên học viên.
    Token `aud=admin` chỉ cấp cho vai trò admin; mọi API /api/admin/* yêu cầu `aud=admin` + role=admin.

Vì sao để token trong cookie httpOnly thay vì localStorage: JavaScript (kể cả mã độc XSS) không đọc được token.
CSRF được chặn bằng SameSite=Lax + header X-Requested-With bắt buộc cho request ghi (xem main.py).
"""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.models import RefreshToken, User

SessionDep = Annotated[AsyncSession, Depends(get_session)]
Client = Literal["web", "admin"]
ISSUER = "polyglot"


# ---------------- Mật khẩu ----------------
def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode()[:72], bcrypt.gensalt(rounds=12)).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode()[:72], hashed.encode())
    except ValueError:
        return False


_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt(rounds=12)).decode()


def verify_password_timing_safe(pw: str, user: User | None) -> bool:
    """Luôn chạy bcrypt kể cả khi username không tồn tại → không dò được username qua thời gian phản hồi."""
    return verify_password(pw, user.password_hash if user else _DUMMY_HASH) and user is not None


# ---------------- Token ----------------
def client_of(request: Request) -> Client:
    return "admin" if request.headers.get("x-client") == "admin" else "web"


def cookie_names(client: Client) -> tuple[str, str]:
    return f"pg_at_{client}", f"pg_rt_{client}"


def _encode(claims: dict) -> str:
    return jwt.encode(claims, get_settings().jwt_secret, algorithm="HS256")


def _decode(token: str, client: Client, typ: str) -> dict:
    data = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"], audience=client, issuer=ISSUER,
                      options={"require": ["exp", "iat", "sub", "jti", "aud", "iss"]})
    if data.get("type") != typ:
        raise jwt.InvalidTokenError("sai loại token")
    return data


def _hash(jti: str) -> str:
    return hashlib.sha256(jti.encode()).hexdigest()


def create_access_token(user: User, client: Client) -> tuple[str, int]:
    s = get_settings()
    now = datetime.now(UTC)
    ttl = s.access_minutes * 60
    claims = {"iss": ISSUER, "aud": client, "sub": str(user.id), "role": user.role, "v": user.token_version,
              "type": "access", "jti": secrets.token_urlsafe(12), "iat": now, "exp": now + timedelta(seconds=ttl)}
    return _encode(claims), ttl


async def issue_tokens(db: AsyncSession, resp: Response, user: User, client: Client, request: Request, family: str | None = None) -> RefreshToken:
    """Cấp cặp access + refresh, ghi refresh vào DB (chỉ lưu hash của jti), đặt cookie."""
    s = get_settings()
    if client == "admin" and user.role != "admin":
        raise HTTPException(403, "Tài khoản không có quyền quản trị")
    now = datetime.now(UTC)
    jti = secrets.token_urlsafe(24)
    exp = now + timedelta(days=s.refresh_days)
    row = RefreshToken(jti=_hash(jti), user_id=user.id, family=family or secrets.token_urlsafe(16), client=client,
                       user_agent=(request.headers.get("user-agent") or "")[:300], expires_at=exp)
    db.add(row)
    refresh = _encode({"iss": ISSUER, "aud": client, "sub": str(user.id), "type": "refresh", "jti": jti, "fam": row.family, "iat": now, "exp": exp})
    access, ttl = create_access_token(user, client)
    at, rt = cookie_names(client)
    common = {"httponly": True, "secure": s.cookie_secure, "samesite": "lax"}
    resp.set_cookie(at, access, max_age=ttl, path="/api", **common)
    resp.set_cookie(rt, refresh, max_age=s.refresh_days * 86400, path="/api/auth", **common)
    return row


def clear_cookies(resp: Response, client: Client) -> None:
    at, rt = cookie_names(client)
    resp.delete_cookie(at, path="/api")
    resp.delete_cookie(rt, path="/api/auth")


async def revoke_family(db: AsyncSession, family: str) -> None:
    await db.execute(update(RefreshToken).where(RefreshToken.family == family, RefreshToken.revoked_at.is_(None)).values(revoked_at=datetime.now(UTC)))


async def revoke_by_token(db: AsyncSession, token: str, client: Client) -> None:
    """Đăng xuất: token phải có chữ ký hợp lệ (cho phép đã hết hạn) và có trong DB thì mới thu hồi chuỗi của nó."""
    try:
        data = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"], audience=client, issuer=ISSUER, options={"verify_exp": False})
    except jwt.PyJWTError:
        return
    if data.get("type") != "refresh":
        return
    row = (await db.execute(select(RefreshToken).where(RefreshToken.jti == _hash(data.get("jti", ""))))).scalar_one_or_none()
    if row:
        await revoke_family(db, row.family)


async def revoke_all(db: AsyncSession, user_id: int) -> None:
    """Đăng xuất mọi thiết bị: thu hồi refresh token + tăng token_version để access token đang sống cũng chết."""
    await db.execute(update(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None)).values(revoked_at=datetime.now(UTC)))
    await db.execute(update(User).where(User.id == user_id).values(token_version=User.token_version + 1))


async def rotate_refresh(db: AsyncSession, request: Request, resp: Response) -> User:
    client = client_of(request)
    token = request.cookies.get(cookie_names(client)[1])
    if not token:
        raise HTTPException(401, "Chưa đăng nhập")
    try:
        data = _decode(token, client, "refresh")
    except jwt.PyJWTError:
        clear_cookies(resp, client)
        raise HTTPException(401, "Phiên đăng nhập hết hạn, hãy đăng nhập lại") from None
    row = (await db.execute(select(RefreshToken).where(RefreshToken.jti == _hash(data["jti"])).with_for_update())).scalar_one_or_none()
    now = datetime.now(UTC)
    if row is None or row.user_id != int(data["sub"]) or row.client != client:
        raise HTTPException(401, "Phiên đăng nhập không hợp lệ")
    if row.revoked_at is not None:
        # Token đã dùng/thu hồi bị gửi lại → có thể đã lộ: khóa cả chuỗi phiên này
        await revoke_family(db, row.family)
        await db.commit()
        clear_cookies(resp, client)
        raise HTTPException(401, "Phiên đăng nhập đã bị thu hồi, hãy đăng nhập lại")
    if row.expires_at <= now:
        raise HTTPException(401, "Phiên đăng nhập hết hạn, hãy đăng nhập lại")
    user = await db.get(User, row.user_id)
    if user is None:
        raise HTTPException(401, "Tài khoản không tồn tại")
    new = await issue_tokens(db, resp, user, client, request, family=row.family)
    row.revoked_at, row.replaced_by = now, new.jti
    await db.commit()
    return user


# ---------------- Dependency ----------------
def _token_from(request: Request, client: Client) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return request.cookies.get(cookie_names(client)[0])


async def current_user(request: Request, db: SessionDep) -> User:
    client = client_of(request)
    token = _token_from(request, client)
    if not token:
        raise HTTPException(401, "Chưa đăng nhập", headers={"WWW-Authenticate": "Bearer"})
    try:
        data = _decode(token, client, "access")
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Access token hết hạn", headers={"WWW-Authenticate": 'Bearer error="invalid_token"'}) from None
    except jwt.PyJWTError:
        raise HTTPException(401, "Token không hợp lệ", headers={"WWW-Authenticate": 'Bearer error="invalid_token"'}) from None
    user = await db.get(User, int(data["sub"]))
    if not user or user.token_version != data.get("v"):
        raise HTTPException(401, "Phiên đăng nhập đã bị thu hồi")
    request.state.client = client
    now = datetime.now(UTC)
    if not user.last_active_at or now - user.last_active_at > timedelta(minutes=5):
        user.last_active_at = now
        await db.commit()
    return user


UserDep = Annotated[User, Depends(current_user)]


def require_role(*roles: str, client: Client | None = None):
    async def dep(request: Request, user: UserDep) -> User:
        if client and request.state.client != client:
            raise HTTPException(403, "Hãy đăng nhập qua trang quản trị")
        if user.role not in roles:
            raise HTTPException(403, "Bạn không có quyền truy cập")
        return user

    return dep


AdminDep = Annotated[User, Depends(require_role("admin", client="admin"))]


def normalize_username(username: str) -> str:
    return username.strip().lower()


async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
    return (await db.execute(select(User).where(User.username == normalize_username(username)))).scalar_one_or_none()
