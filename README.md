# Havoy — học tiếng Anh, Trung, Hàn cho công việc

Repo này gồm:

- 15 khóa học: 3 ngôn ngữ × 5 lĩnh vực (Giao tiếp, Văn phòng, Khách sạn/Resort, Nhà hàng, CNTT).
- Mỗi khóa có 5 cấp, có 15 dạng bài.
- Chấm phát âm bằng AI.
- Thống kê theo tuần.
- Trang góp ý.
- Web admin để tạo bài bằng AI và kiểm duyệt nội dung.

| Thư mục | Nội dung |
|---|---|
| `apps/api` | FastAPI + SQLAlchemy 2 (async) + Alembic + PostgreSQL |
| `apps/web` | Web học viên — React 19, Redux Toolkit (RTK Query qua axios), Tailwind 4, Ant Design 6, Hugeicons |
| `apps/admin` | Web quản trị — cùng stack |
| `packages/shared` | axios client, kiểu dữ liệu, chấm bài phía trình duyệt, ghi âm WAV, TTS |
| `mockup/` | Mockup HTML ban đầu |
| `ARCHITECTURE.md`, `TESTING.md` | Thiết kế kiến trúc và kiểm thử |

## Chạy trên máy

Cần cài sẵn: Docker, [uv](https://docs.astral.sh/uv/) và Node 20 trở lên.

**1. Khởi động database** (PostgreSQL 16, cổng 5434):

```powershell
docker compose up -d db
```

**2. Chạy API** (cổng 8010):

```powershell
cd apps/api
uv sync
uv run alembic upgrade head
uv run python -m app.seed.run --demo
uv run uvicorn app.main:app --reload --port 8010
```

Lệnh `alembic upgrade head` tạo bảng. Lệnh seed tạo 15 khóa, 6 bài mẫu, tài khoản admin và một học viên demo. Tài liệu API ở http://localhost:8010/api/docs.

**3. Chạy 2 web** (mở 2 terminal, chạy ở thư mục gốc repo):

```powershell
npm install
npm run dev:web
```

```powershell
npm run dev:admin
```

- Web học viên: http://localhost:5173
- Web admin: http://localhost:5174

Tài khoản dev (đổi trong `apps/api/.env`):

| Vai trò | Username | Mật khẩu |
|---|---|---|
| `admin` | `admin` | `admin12345` |
| `user` (học viên demo, có sẵn lịch sử 14 ngày) | `hocvien` | `hocvien123` |

### Xem database bằng DBeaver

Tạo kết nối PostgreSQL mới với thông tin sau:

| Trường | Giá trị |
|---|---|
| Host | `localhost` |
| Port | `5434` |
| Database | `polyglot` |
| User | `polyglot` |
| Password | `polyglot` |

Các bảng chính:

| Bảng | Nội dung |
|---|---|
| `courses`, `levels`, `lessons` | Khóa học, cấp, bài học. Nội dung bài nằm ở cột JSONB `content` |
| `attempts` | Từng lượt làm bài |
| `user_daily_stats` | Thống kê cộng dồn theo ngày và kỹ năng |
| `speech_attempts` | Kết quả chấm phát âm |
| `feedback` | Góp ý của học viên |
| `content_flags` | Hàng chờ kiểm duyệt |
| `ai_jobs` | Các lượt tạo bài bằng AI |
| `ai_usage` | Lượng dùng AI (token / ký tự / giây audio) |

## Đăng nhập và phân quyền

Đăng ký và đăng nhập bằng **username** (không dùng email):

- Username dài 3–30 ký tự, chỉ gồm chữ không dấu, số, `_` và `.`.
- Username không phân biệt hoa thường: `Minh_Nguyen` và `minh_nguyen` là cùng một tài khoản.
- Khi đăng ký hoặc đổi mật khẩu phải nhập **xác nhận mật khẩu**. Server cũng tự kiểm tra 2 mật khẩu có khớp nhau không.

Hệ thống có 2 vai trò:

| Vai trò | Được làm gì |
|---|---|
| `user` | Dùng web học. Người đăng ký mới mặc định là `user` |
| `admin` | Dùng thêm web quản trị và toàn bộ `/api/admin/*`. Đổi vai trò trong web admin, mục **Người học → chi tiết** |

Đăng nhập dùng 2 loại JWT (HS256, ký bằng `JWT_SECRET`):

| Token | Thời hạn | Nơi lưu | Ghi chú |
|---|---|---|---|
| Access token | 60 phút (`ACCESS_MINUTES`) | Cookie httpOnly `pg_at_<web\|admin>`, gửi kèm mọi request `/api` | Client khác trình duyệt có thể gửi qua header `Authorization: Bearer` |
| Refresh token | 30 ngày (`REFRESH_DAYS`) | Cookie httpOnly `pg_rt_<web\|admin>`, chỉ gửi tới `/api/auth` | Mỗi token có một dòng trong bảng `refresh_tokens` |

Cách hệ thống xử lý token:

- **Tự làm mới**: khi access token hết hạn, axios tự gọi `POST /api/auth/refresh` rồi gửi lại request. Người dùng không phải đăng nhập lại.
- **Xoay vòng refresh token**: mỗi lần refresh, token cũ bị thu hồi và một cặp token mới được cấp.
- **Chống dùng lại token**: nếu ai đó gửi lại một refresh token đã bị thu hồi, có thể token đã lộ. Hệ thống sẽ thu hồi toàn bộ chuỗi phiên đó và bắt đăng nhập lại.
- **Thu hồi ngay lập tức**: khi đổi mật khẩu, đổi vai trò hoặc bấm "Đăng xuất khỏi mọi thiết bị", tất cả token đang có hiệu lực bị vô hiệu ngay.
- **Tách phiên web học và web admin**: client gửi header `X-Client`. Token của web quản trị (`aud=admin`) chỉ cấp cho tài khoản admin, nên đăng nhập web admin không ghi đè phiên ở web học.
- **Vì sao lưu token trong cookie httpOnly**: JavaScript không đọc được token, nên dù trang bị XSS thì token vẫn không bị lấy. CSRF được chặn bằng `SameSite=Lax` cộng với header `X-Requested-With` bắt buộc.

Các endpoint xác thực:

| Endpoint | Chức năng |
|---|---|
| `POST /api/auth/login` | Đăng nhập |
| `POST /api/auth/register` | Đăng ký (chỉ web học) |
| `POST /api/auth/refresh` | Làm mới token |
| `POST /api/auth/logout` | Đăng xuất thiết bị này |
| `POST /api/auth/logout-all` | Đăng xuất mọi thiết bị |
| `GET /api/auth/sessions` | Xem các phiên đang hoạt động |
| `POST /api/auth/password` | Đổi mật khẩu |

Cron `/api/cron/cleanup` chạy hằng ngày để dọn các refresh token đã hết hạn.

Hiện **chưa có** giới hạn số lần đăng nhập sai. Nên thêm trước khi chạy thật, ví dụ khóa tạm sau 5 lần sai liên tiếp.

## Gắn API key

Sửa file `apps/api/.env`. Nếu file chưa có, sao chép từ `.env.example`.

**`XAI_API_KEY`** bật các tính năng sau:

- Tạo bài bằng AI: Grok lập dàn ý, soạn bài, rồi tự review chéo.
- Audio mẫu: TTS, chỉ sinh một lần cho mỗi câu rồi dùng lại.
- Chấm phát âm: speech-to-text rồi so với câu mẫu. Tiếng Trung có kiểm tra thêm thanh điệu.
- Nút "Giải thích thêm" sau khi chấm phát âm.

Nếu chưa có key:

- Audio mẫu dùng giọng đọc của trình duyệt.
- Điểm phát âm là **giả lập** (giao diện có ghi rõ).
- Nút tạo bài bằng AI báo chưa cấu hình.

**`AZURE_SPEECH_KEY`** là tùy chọn. Khi có key này, hệ thống dùng Azure để chấm phát âm chính xác tới từng âm vị. x.ai STT không trả điểm phát âm, nên chỉ phát hiện được chữ đọc sai, bỏ sót hoặc sai thanh.

**`CLOUDINARY_URL`** dùng để lưu ảnh đại diện. Cách lấy: vào Cloudinary Dashboard → **API Keys**, sao chép dòng *API environment variable*, có dạng `cloudinary://<api_key>:<api_secret>@<cloud_name>`.

- Ảnh đi theo đường: trình duyệt gửi lên API của mình → server kiểm tra → server đẩy lên Cloudinary.
- Server kiểm tra **nội dung file** (JPG/PNG/WebP/GIF, tối đa 3 MB), không tin đuôi file hay content-type do trình duyệt gửi.
- Ảnh gốc được thu nhỏ còn tối đa 512 px ngay khi upload. Khi hiển thị, ảnh được cắt vuông 256 px theo khuôn mặt, định dạng và chất lượng tự chọn.
- Mỗi người dùng chỉ có một ảnh, lưu ở `havoy/avatars/user_<id>`. Ảnh mới ghi đè ảnh cũ. URL có số version nên trình duyệt luôn thấy ảnh mới.
- Chưa có key thì nút tải ảnh báo "Chưa cấu hình Cloudinary". Người dùng vẫn có avatar là chữ cái đầu của tên.

Key chỉ nằm ở backend, React không bao giờ thấy key.

## Kiểm thử

**Backend**: pytest dùng Postgres thật, chạy bằng testcontainers nên Docker phải đang chạy. Test không gọi x.ai hay Azure thật.

```powershell
cd apps/api
uv run pytest
```

Nếu muốn dùng một database có sẵn thay vì testcontainers, đặt biến môi trường `TEST_DATABASE_URL`.

**Frontend**: unit test của phần dùng chung và typecheck cả 2 web.

```powershell
npm test
npm run typecheck
```

## Deploy lên Vercel

Tạo 3 project Vercel từ cùng một repo:

| Project | Root Directory | Ghi chú |
|---|---|---|
| API | `apps/api` | Python. File `index.py` export app FastAPI. Đặt ở region `sin1` (Singapore). Có sẵn 2 cron |
| Web học viên | `apps/web` | Vite |
| Web admin | `apps/admin` | Vite |

Các bước:

1. **Database**: thêm Neon Postgres từ Vercel Marketplace, chọn region `ap-southeast-1`.
   - Trên project API, đặt `DATABASE_URL` bằng URL dạng **pooled** và đặt `DB_POOLED=true`.
   - Chạy migration từ máy bạn, trỏ vào URL không qua pooler: `uv run alembic upgrade head`.
   - Chạy seed (không thêm `--demo`): `uv run python -m app.seed.run`.
2. **Biến môi trường của API**: `ENV=prod`, `COOKIE_SECURE=true`, `JWT_SECRET`, `XAI_API_KEY`, `CRON_SECRET`, `CORS_ORIGINS`.
3. **Việc nền khi tạo bài bằng AI**: dùng Upstash QStash. Đặt `QSTASH_TOKEN`, `QSTASH_CURRENT_SIGNING_KEY`, `QSTASH_NEXT_SIGNING_KEY`, và `PUBLIC_API_URL` (domain của project API).
4. **Audio TTS**: dùng Cloudflare R2. Đặt `STORAGE_BACKEND=s3` và các biến `S3_*`.
5. **Hai web**: trong `apps/web/vercel.json` và `apps/admin/vercel.json`, thay `YOUR-API-PROJECT.vercel.app` bằng domain của project API. Web gọi `/api/*` trên chính domain của nó, nên cookie phiên vẫn là first-party.

## Nội dung có sẵn và việc còn lại

- **Chương trình học**: mỗi khóa có 5 cấp, mỗi cấp 4 bài, mỗi bài 21–22 bước. Danh sách chủ đề nằm trong `apps/api/app/seed/syllabus.py`; nội dung từng bài nằm trong `apps/api/app/seed/curriculum/<ngôn ngữ>/<lĩnh vực>/level<N>.json`.
  - **Tiếng Anh: đủ 5 khóa**, gồm 98 bài mới cộng 2 bài mẫu, tổng cộng 100 bài.
  - **Tiếng Trung: đủ 5 khóa**, gồm 98 bài mới cộng 2 bài mẫu, tổng cộng 100 bài.
  - **Tiếng Hàn: đủ 5 khóa** (cấp 1–5), vượt qua bộ kiểm tra với 0 lỗi. Phần romanization (`reading`) do máy chưa kiểm chứng, nên nhờ người biết tiếng Hàn rà lại.
  - Quy tắc soạn bài nằm trong `apps/api/app/seed/curriculum/AUTHORING.md`. Kiểm tra nội dung bằng lệnh `uv run python -m app.seed.check_curriculum [lang] [domain] [level]`.
  - `uv run python -m app.seed.run` nạp toàn bộ nội dung vào database và chạy lại được nhiều lần: thêm bài mới, cập nhật bài seed khi file đổi, giữ nguyên bài admin đã sửa.
- **Danh sách từ theo cấp** (HSK, TOPIK, CEFR) chưa có sẵn. Nhập bằng `POST /api/admin/wordlists`; khi có dữ liệu, validator sẽ báo từ vượt cấp.
- **Tìm tài liệu thực tế tự động** (YouTube Data API, RSS) chưa làm. Hiện admin dán link, tự viết tóm tắt và trích đoạn ngắn, rồi bấm **AI viết câu hỏi**.
- **Hội thoại trực tiếp bằng giọng nói với AI** chưa làm, đúng như đã thống nhất là để làm sau.
