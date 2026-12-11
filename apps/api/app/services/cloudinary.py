"""Upload / xóa ảnh trên Cloudinary bằng REST API có ký (không cần SDK).

API secret chỉ nằm ở server. Trình duyệt gửi ảnh lên API của mình, server kiểm tra rồi mới đẩy lên Cloudinary.
Tài liệu: https://cloudinary.com/documentation/image_upload_api_reference
"""

import hashlib
import time
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException

from app.config import get_settings

API = "https://api.cloudinary.com/v1_1"
# Ảnh gốc được thu về tối đa 512×512 ngay khi upload (incoming transformation) để không lưu ảnh nặng
INCOMING = "c_limit,w_512,h_512"
# Ảnh hiển thị: cắt vuông theo khuôn mặt, tự chọn định dạng/chất lượng
DELIVERY = "c_fill,g_face,w_256,h_256,q_auto,f_auto"

_MAGIC = (
    (b"\xff\xd8\xff", "jpeg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
)


@dataclass
class Creds:
    cloud: str
    key: str
    secret: str


def creds() -> Creds | None:
    s = get_settings()
    if s.cloudinary_url:
        u = urlsplit(s.cloudinary_url)
        if u.scheme == "cloudinary" and u.hostname and u.username and u.password:
            return Creds(u.hostname, u.username, u.password)
    if s.cloudinary_cloud_name and s.cloudinary_api_key and s.cloudinary_api_secret:
        return Creds(s.cloudinary_cloud_name, s.cloudinary_api_key, s.cloudinary_api_secret)
    return None


def sniff_image(data: bytes) -> str | None:
    """Nhận diện ảnh theo nội dung file (không tin content-type/đuôi file do client gửi)."""
    for magic, kind in _MAGIC:
        if data.startswith(magic):
            return kind
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def sign(params: dict, secret: str) -> str:
    payload = "&".join(f"{k}={params[k]}" for k in sorted(params) if params[k] not in (None, ""))
    return hashlib.sha1((payload + secret).encode()).hexdigest()


def delivery_url(secure_url: str) -> str:
    """Chèn transformation hiển thị vào URL Cloudinary trả về."""
    return secure_url.replace("/image/upload/", f"/image/upload/{DELIVERY}/", 1)


def _require() -> Creds:
    c = creds()
    if not c:
        raise HTTPException(503, "Chưa cấu hình Cloudinary nên chưa tải ảnh lên được")
    return c


async def upload_avatar(user_id: int, data: bytes) -> str:
    c = _require()
    params = {
        "folder": get_settings().cloudinary_folder,
        "public_id": f"user_{user_id}",
        "overwrite": "true",
        "invalidate": "true",
        "transformation": INCOMING,
        "timestamp": str(int(time.time())),
    }
    form = {**params, "api_key": c.key, "signature": sign(params, c.secret)}
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(f"{API}/{c.cloud}/image/upload", data=form, files={"file": ("avatar", data)})
    if r.status_code != 200:
        msg = r.json().get("error", {}).get("message", "") if r.headers.get("content-type", "").startswith("application/json") else ""
        raise HTTPException(502, f"Cloudinary từ chối ảnh{': ' + msg if msg else ''}")
    return delivery_url(r.json()["secure_url"])


async def delete_avatar(user_id: int) -> None:
    c = creds()
    if not c:
        return
    params = {"public_id": f"{get_settings().cloudinary_folder}/user_{user_id}", "invalidate": "true", "timestamp": str(int(time.time()))}
    form = {**params, "api_key": c.key, "signature": sign(params, c.secret)}
    async with httpx.AsyncClient(timeout=15) as client:
        await client.post(f"{API}/{c.cloud}/image/destroy", data=form)
