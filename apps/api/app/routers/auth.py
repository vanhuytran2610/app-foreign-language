"""Đăng ký / đăng nhập / làm mới token / đăng xuất.

Header `X-Client: admin` = web quản trị (chỉ role admin đăng nhập được), mặc định = web người học.
Token nằm trong cookie httpOnly; body trả về thông tin user + thời hạn access token.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, File, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import select

from app.config import get_settings
from app.models import RefreshToken, User
from app.services import cloudinary
from app.security import (
    SessionDep, UserDep, clear_cookies, client_of, cookie_names, get_user_by_username, hash_password, issue_tokens, revoke_all,
    revoke_by_token, rotate_refresh, verify_password, verify_password_timing_safe,
)

router = APIRouter(prefix="/auth", tags=["auth"])


USERNAME_RE = r"^[A-Za-z0-9_.]{3,30}$"


class RegisterIn(BaseModel):
    username: str = Field(pattern=USERNAME_RE, description="3–30 ký tự: chữ không dấu, số, _ hoặc .")
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=72)
    confirm_password: str = Field(max_length=72)

    @field_validator("username")
    @classmethod
    def _username(cls, v: str) -> str:
        if v.startswith(".") or v.endswith(".") or ".." in v:
            raise ValueError("username không được bắt đầu/kết thúc bằng dấu chấm hoặc có 2 dấu chấm liền nhau")
        return v.lower()

    @model_validator(mode="after")
    def _match(self):
        if self.password != self.confirm_password:
            raise ValueError("Mật khẩu xác nhận không khớp")
        return self


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=30)
    password: str = Field(max_length=72)


class ProfileIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    daily_goal_min: int | None = Field(default=None, ge=5, le=120)


class PasswordIn(BaseModel):
    current: str
    new: str = Field(min_length=8, max_length=72)
    confirm: str = Field(max_length=72)

    @model_validator(mode="after")
    def _match(self):
        if self.new != self.confirm:
            raise ValueError("Mật khẩu xác nhận không khớp")
        return self


def user_out(u: User) -> dict:
    return {"id": u.id, "username": u.username, "name": u.name, "role": u.role, "avatar_url": u.avatar_url, "daily_goal_min": u.daily_goal_min, "created_at": u.created_at}


def session_out(u: User) -> dict:
    return {**user_out(u), "access_expires_in": get_settings().access_minutes * 60}


@router.post("/register", status_code=201)
async def register(body: RegisterIn, request: Request, resp: Response, db: SessionDep):
    if client_of(request) == "admin":
        raise HTTPException(403, "Không đăng ký được tài khoản quản trị")
    if await get_user_by_username(db, body.username):
        raise HTTPException(409, "Username này đã có người dùng")
    u = User(username=body.username, password_hash=hash_password(body.password), name=body.name.strip(), role="user")
    db.add(u)
    await db.flush()
    await issue_tokens(db, resp, u, "web", request)
    await db.commit()
    await db.refresh(u)
    return session_out(u)


@router.post("/login")
async def login(body: LoginIn, request: Request, resp: Response, db: SessionDep):
    client = client_of(request)
    u = await get_user_by_username(db, body.username)
    if not verify_password_timing_safe(body.password, u):
        raise HTTPException(401, "Username hoặc mật khẩu không đúng")
    assert u is not None
    if client == "admin" and u.role != "admin":
        raise HTTPException(403, "Tài khoản không có quyền quản trị")
    await issue_tokens(db, resp, u, client, request)
    await db.commit()
    return session_out(u)


@router.post("/refresh")
async def refresh(request: Request, resp: Response, db: SessionDep):
    """Đổi refresh token (cookie) lấy cặp token mới. Token cũ bị thu hồi ngay (rotation)."""
    u = await rotate_refresh(db, request, resp)
    return session_out(u)


@router.post("/logout", status_code=204)
async def logout(request: Request, resp: Response, db: SessionDep):
    """Thu hồi chuỗi refresh token của thiết bị này và xóa cookie."""
    client = client_of(request)
    token = request.cookies.get(cookie_names(client)[1])
    if token:
        await revoke_by_token(db, token, client)
        await db.commit()
    clear_cookies(resp, client)


@router.post("/logout-all", status_code=204)
async def logout_all(user: UserDep, request: Request, resp: Response, db: SessionDep):
    """Đăng xuất khỏi mọi thiết bị (cả web học và web quản trị)."""
    await revoke_all(db, user.id)
    await db.commit()
    clear_cookies(resp, client_of(request))


@router.get("/me")
async def me(user: UserDep):
    return user_out(user)


@router.get("/sessions")
async def sessions(user: UserDep, db: SessionDep):
    """Các phiên đăng nhập đang hoạt động của tài khoản."""
    rows = (await db.execute(
        select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None), RefreshToken.expires_at > datetime.now(UTC))
        .order_by(RefreshToken.created_at.desc())
    )).scalars().all()
    return [{"client": r.client, "user_agent": r.user_agent, "created_at": r.created_at, "expires_at": r.expires_at} for r in rows]


@router.patch("/me")
async def update_me(body: ProfileIn, user: UserDep, db: SessionDep):
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(user, k, v.strip() if isinstance(v, str) else v)
    await db.commit()
    return user_out(user)


@router.post("/avatar")
async def upload_avatar(user: UserDep, db: SessionDep, file: UploadFile = File(...)):
    """Nhận ảnh JPEG/PNG/WebP/GIF ≤ 3 MB, kiểm tra nội dung rồi đẩy lên Cloudinary."""
    limit = get_settings().max_avatar_bytes
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"Ảnh tối đa {limit // 1_000_000} MB")
    if not cloudinary.sniff_image(data):
        raise HTTPException(415, "Chỉ nhận ảnh JPG, PNG, WebP hoặc GIF")
    user.avatar_url = await cloudinary.upload_avatar(user.id, data)
    await db.commit()
    return user_out(user)


@router.delete("/avatar")
async def delete_avatar(user: UserDep, db: SessionDep):
    if user.avatar_url:
        await cloudinary.delete_avatar(user.id)
        user.avatar_url = None
        await db.commit()
    return user_out(user)


@router.post("/password", status_code=204)
async def change_password(body: PasswordIn, user: UserDep, request: Request, db: SessionDep, resp: Response):
    if not verify_password(body.current, user.password_hash):
        raise HTTPException(400, "Mật khẩu hiện tại không đúng")
    user.password_hash = hash_password(body.new)
    await revoke_all(db, user.id)  # đăng xuất mọi phiên khác
    await db.flush()
    await db.refresh(user)
    await issue_tokens(db, resp, user, client_of(request), request)  # giữ phiên hiện tại
    await db.commit()

