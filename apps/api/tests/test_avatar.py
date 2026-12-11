"""Avatar: kiểm tra file, ký request Cloudinary, endpoint upload/xóa (Cloudinary được giả lập)."""

import hashlib

from app.services import cloudinary

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


def test_sniff_image():
    assert cloudinary.sniff_image(PNG) == "png"
    assert cloudinary.sniff_image(JPG) == "jpeg"
    assert cloudinary.sniff_image(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "webp"
    assert cloudinary.sniff_image(b"<svg xmlns='http://www.w3.org/2000/svg'/>") is None
    assert cloudinary.sniff_image(b"%PDF-1.7") is None


def test_signature_matches_cloudinary_spec():
    # Theo tài liệu Cloudinary: sắp xếp tham số theo tên, nối bằng &, thêm api_secret rồi SHA-1
    params = {"timestamp": "1315060510", "public_id": "sample_image", "eager": "w_400,h_300,c_pad|w_260,h_200,c_crop"}
    expected = hashlib.sha1(b"eager=w_400,h_300,c_pad|w_260,h_200,c_crop&public_id=sample_image&timestamp=1315060510abcd").hexdigest()
    assert cloudinary.sign(params, "abcd") == expected


def test_delivery_url_adds_face_crop():
    url = cloudinary.delivery_url("https://res.cloudinary.com/demo/image/upload/v17/havoy/avatars/user_1.png")
    assert url == f"https://res.cloudinary.com/demo/image/upload/{cloudinary.DELIVERY}/v17/havoy/avatars/user_1.png"


async def test_upload_and_delete_avatar(learner, monkeypatch):
    calls = []

    async def fake_upload(user_id, data):
        calls.append(("up", user_id, len(data)))
        return f"https://res.cloudinary.com/demo/image/upload/{cloudinary.DELIVERY}/v1/havoy/avatars/user_{user_id}.png"

    async def fake_delete(user_id):
        calls.append(("del", user_id))

    monkeypatch.setattr(cloudinary, "upload_avatar", fake_upload)
    monkeypatch.setattr(cloudinary, "delete_avatar", fake_delete)
    r = await learner.post("/api/auth/avatar", files={"file": ("a.png", PNG, "image/png")})
    assert r.status_code == 200 and r.json()["avatar_url"].endswith(".png")
    assert (await learner.get("/api/auth/me")).json()["avatar_url"] == r.json()["avatar_url"]
    r = await learner.delete("/api/auth/avatar")
    assert r.status_code == 200 and r.json()["avatar_url"] is None
    assert [c[0] for c in calls] == ["up", "del"]


async def test_avatar_rejects_bad_files(learner, monkeypatch):
    monkeypatch.setattr(cloudinary, "upload_avatar", lambda *a: (_ for _ in ()).throw(AssertionError("không được gọi")))
    fake_png = b"<script>alert(1)</script>"
    assert (await learner.post("/api/auth/avatar", files={"file": ("a.png", fake_png, "image/png")})).status_code == 415
    big = PNG + b"\x00" * 3_000_001
    assert (await learner.post("/api/auth/avatar", files={"file": ("a.png", big, "image/png")})).status_code == 413


async def test_avatar_without_cloudinary_config(learner, monkeypatch):
    monkeypatch.setattr(cloudinary, "creds", lambda: None)
    assert (await learner.post("/api/auth/avatar", files={"file": ("a.png", PNG, "image/png")})).status_code == 503


async def test_avatar_requires_login(anon):
    assert (await anon.post("/api/auth/avatar", files={"file": ("a.png", PNG, "image/png")})).status_code == 401
