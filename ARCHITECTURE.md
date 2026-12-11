# Kiến trúc — Website học ngoại ngữ (bản 3)

Mockup (không gọi API thật, mọi số liệu đều là dữ liệu mẫu):
- Web học viên: [mockup/index.html](mockup/index.html)
- Web quản trị: [mockup/admin.html](mockup/admin.html)

Thiết kế kiểm thử: [TESTING.md](TESTING.md)

Thay đổi so với bản 2:
- **Hai website riêng**: web học viên và web admin, dùng chung một API.
- **Bỏ phần hội thoại trực tiếp với AI** (nhập vai, nói tự do). AI chỉ dùng để **chấm phát âm từ và câu**. Phần học giao tiếp vẫn giữ, nhưng ở dạng bài hội thoại theo kịch bản (nghe, chọn câu đáp), không có voice trực tiếp.
- **Tài liệu thực tế** đính kèm từng bài: bài báo, video YouTube, link, có bài tập đi kèm.
- **Trang góp ý (feedback)** lưu vào database. Học viên có nút **Báo lỗi** ở từng bước bài tập.
- **Thống kê theo tuần** cho học viên và admin, so sánh với tuần trước. Dữ liệu này làm nền cho tính năng gợi ý (recommendation) sau này.
- **Host toàn bộ trên Vercel.**
- Thêm phần **hiệu năng** và **kiểm chứng tính đúng đắn của dữ liệu**.

---

## 1. Host toàn bộ trên Vercel với FastAPI + PostgreSQL: được không?

**Được**, với vài điều chỉnh vì Vercel là nền tảng serverless (không có server chạy liên tục):

| Nhu cầu | Trên Vercel | Ghi chú |
|---|---|---|
| FastAPI | Chạy được, Vercel tự nhận FastAPI. **Cả app được build thành 1 Vercel Function** | Thời gian chạy tối đa mỗi request (Fluid compute): Hobby 300 s; Pro mặc định 300 s, tối đa 800 s |
| PostgreSQL | **Neon** qua Vercel Marketplace (Vercel Postgres cũ đã chuyển sang Neon) | Dùng chuỗi kết nối **pooled** (`DATABASE_URL`, PgBouncer). Pool phía app nhỏ, 1–2 kết nối. Neon hỗ trợ `pgvector` |
| Redis (cache, giới hạn lượt dùng) | **Upstash Redis** qua Marketplace | Gọi qua HTTP, hợp với serverless |
| Job nền (AI sinh khóa học, TTS hàng loạt) | **Không có worker chạy liên tục** → dùng **Upstash QStash** (hàng đợi gọi HTTP) hoặc Vercel Queues nếu có cho Python | Chia việc thành job nhỏ: mỗi job sinh **1 bài**, chạy dưới 300 s |
| Việc định kỳ (kiểm tra link chết, tổng hợp thống kê ngày) | **Vercel Cron** gọi endpoint `/api/cron/*` | Bảo vệ bằng `CRON_SECRET` |
| Lưu audio | **Cloudflare R2** (API S3, dùng `boto3`) hoặc Vercel Blob | Audio mẫu phát thẳng từ CDN, không đi qua API |
| Upload ghi âm | Body request bị giới hạn khoảng **4,5 MB** | Ghi âm 10 giây, WAV 16 kHz mono chỉ khoảng 320 KB → gửi thẳng lên API được |
| `ffmpeg` | Nên tránh trong function | Trình duyệt tự chuyển bản ghi sang WAV 16 kHz mono (Web Audio API) trước khi gửi |

Những điểm cần lưu ý:
- **Cold start Python**: lần gọi đầu sau một lúc không có ai dùng có thể chậm khoảng 1–3 giây (ước tính, cần đo thực tế). Fluid compute giảm hiện tượng này. Không import thư viện nặng ở cấp module.
- **Gói Hobby của Vercel chỉ dành cho dự án cá nhân, phi thương mại.** Nếu website thu tiền hoặc chạy cho doanh nghiệp thì cần gói Pro.
- Nếu sau này cần job chạy dài hoặc WebSocket (hội thoại giọng nói thời gian thực), tách riêng một service nhỏ sang nền tảng có server chạy liên tục (Railway, Fly.io, Render). Phần còn lại vẫn để trên Vercel.

### Có cần đổi sang Node.js + MongoDB không?
**Không cần.** FastAPI + Postgres chạy được trên Vercel. Node.js + MongoDB cũng chạy được (MongoDB Atlas có trên Vercel Marketplace), nhưng sẽ mất nhiều thứ:

| | FastAPI + Postgres (đang chọn) | Node.js + MongoDB |
|---|---|---|
| Chạy trên Vercel | Được (Python function + Neon) | Được, cold start Node nhanh hơn một chút |
| Thống kê tuần, tiến độ, góp ý, quyền admin | SQL, JOIN, GROUP BY, transaction: tự nhiên | Aggregation pipeline, dễ lệch dữ liệu nếu không cẩn thận với transaction |
| Nội dung bài linh hoạt | JSONB đủ dùng | Rất hợp |
| Kiểm chứng tiếng Trung/Hàn (`pypinyin`, `jieba`, romanize) | Có sẵn, chín muồi | Thư viện JS ít và yếu hơn, phải tự viết thêm hoặc gọi service Python |
| Vector cho gợi ý, chống trùng | pgvector | Atlas Vector Search (được) |

Chỉ nên đổi nếu nhóm hoàn toàn không dùng Python. Khi đó nên chọn **NestJS + PostgreSQL** (vẫn giữ Postgres), và phần kiểm chứng ngôn ngữ để trong một Python function riêng trên Vercel.

### Bố trí các project trên Vercel

```
1 repo (monorepo), 3 project Vercel:
  apps/web    → learn.<domain>    React (Vite) — web học viên
  apps/admin  → admin.<domain>    React (Vite) — web quản trị
  apps/api    → api.<domain>      FastAPI — 1 Vercel Function
```

Cả hai web dùng **rewrite** `/api/*` → project API, nên trình duyệt thấy cùng domain: cookie đăng nhập đơn giản hơn và không phải cấu hình CORS. Web admin còn được bảo vệ thêm: API kiểm tra `role = admin` ở mọi route `/api/admin/*`.

**Xác thực:** JWT access token (15 phút) + refresh token (30 ngày, xoay vòng, phát hiện dùng lại, lưu trong bảng `refresh_tokens`), đều nằm trong cookie httpOnly. Có 2 vai trò `user` | `admin`. Token của web admin mang `aud=admin` và chỉ cấp cho admin. Chi tiết trong README, mục *Đăng nhập và phân quyền*.

```mermaid
flowchart LR
  U[Web học viên] -->|/api rewrite| A[FastAPI<br/>Vercel Function]
  M[Web admin] -->|/api rewrite| A
  A --> P[(Neon Postgres<br/>pooled)]
  A --> R[(Upstash Redis)]
  A -->|đẩy job| Q[QStash]
  Q -->|gọi lại /api/jobs/*| A
  C[Vercel Cron] -->|/api/cron/*| A
  A --> X[x.ai: Grok · TTS]
  A --> Z[Azure Speech:<br/>chấm phát âm]
  A --> S[(R2 / Blob<br/>audio)]
  U -->|phát audio| S
```

---

## 2. Stack

| Lớp | Chọn |
|---|---|
| Database | PostgreSQL trên Neon (JSONB, pgvector) |
| Backend | FastAPI, SQLAlchemy 2 (async, `asyncpg`), Alembic, Pydantic v2 |
| Frontend (2 app) | React + TypeScript + Vite, Redux Toolkit (RTK Query + `axiosBaseQuery`), **axios**, Tailwind, Ant Design, Hugeicons. Hai app dùng chung `packages/ui`, `packages/api-client` |
| AI | **x.ai Grok**: sinh nội dung, kiểm tra chéo nội dung, chấm độ liên quan của tài liệu. **x.ai TTS**: audio mẫu |
| Chấm phát âm | `PRON_PROVIDER=auto`: mặc định **x.ai STT** (`grok-voice-transcribe-2.0`) nhận dạng rồi so với câu mẫu (sai chữ / bỏ sót / sai thanh tiếng Trung qua pinyin) — dùng chung credits x.ai. Tùy chọn **Azure Pronunciation Assessment** (`en-US`, `zh-CN`, `ko-KR`) khi cần điểm tới từng âm vị |
| Tài liệu thực tế | YouTube Data API (tìm video, kiểm tra phụ đề và quyền nhúng), RSS của các nguồn báo trong danh sách cho phép |

---

## 3. Các dạng bài (15 dạng, không còn hội thoại trực tiếp với AI)

Mỗi bước bài tập có trường `skill` để thống kê theo kỹ năng.

| `skill` | Dạng bài (`type`) | Chấm |
|---|---|---|
| **Từ vựng** | `vocab_card`, `match_pairs`, `image_choice`, `listen_choose`, `dictation` | Trình duyệt / server |
| **Phát âm** | `tone_pick` (nghe phân biệt), **`pron_word`** (đọc từ), **`pron_sentence`** (đọc câu) | Azure (2 dạng `pron_*`) |
| **Ngữ pháp** | `grammar_card` (thẻ giải thích mẫu ngữ pháp), `fill_blank`, `arrange` | Trình duyệt |
| **Giao tiếp** | `listen_dialogue` (nghe tình huống), `situation_choice`, **`convo_choice`** (hội thoại nhiều lượt theo kịch bản, chọn câu đáp) | Trình duyệt |
| **Thực tế** | **`real_world`** (đọc bài báo hoặc xem video, rồi trả lời câu hỏi về từ vựng và nội dung) | Trình duyệt |

Hội thoại nhập vai bằng giọng nói với AI để dành cho giai đoạn sau. Khi đó chỉ cần thêm dạng bài, không phải đổi schema.

### Luồng chấm phát âm (AI chỉ dùng ở đây)
1. Trình duyệt ghi âm, chuyển sang WAV 16 kHz mono, rồi gửi `POST /api/speech/assess` (multipart, khoảng 100–400 KB).
2. FastAPI gọi Azure Pronunciation Assessment ngay trong request đó, với `referenceText` = từ hoặc câu mẫu. Gọi đồng bộ, không cần hàng đợi.
3. Nhận xét tiếng Việt được tạo **bằng luật từ kết quả Azure**, ví dụ: âm tiết điểm dưới 60 kèm sai thanh điệu → câu nhận xét lấy từ mẫu có sẵn. Không tốn thời gian chờ và chi phí LLM. Nút "Giải thích thêm" mới gọi Grok.
4. Mặc định chỉ lưu điểm, **không lưu file ghi âm** (đỡ dung lượng, đỡ rủi ro dữ liệu cá nhân).

---

## 4. Tài liệu thực tế đính kèm bài học

Mục tiêu: mỗi bài có 1–3 tài liệu thật (bài báo, video, link) dùng đúng từ vựng hoặc ngữ pháp của bài, để học viên thấy chúng được dùng ngoài đời.

**Quy trình tìm và duyệt:**
1. **Tìm ứng viên**:
   - Video: YouTube Data API, tìm theo từ khóa của bài, lọc theo ngôn ngữ và độ dài, chỉ lấy video **có phụ đề** và **cho phép nhúng**.
   - Bài báo: đọc RSS của các nguồn trong **danh sách cho phép** (domain uy tín theo từng ngôn ngữ, admin tự quản lý danh sách này).
2. **Chấm độ liên quan**:
   - `coverage` = tỷ lệ từ vựng của bài xuất hiện trong bài báo hoặc phụ đề. Tính bằng tách từ: `jieba` cho tiếng Trung, tách từ cho tiếng Hàn, chuẩn hóa từ gốc cho tiếng Anh.
   - Grok đánh giá thêm: độ khó có hợp với cấp không, nội dung có phù hợp không.
3. **Grok soạn bài tập `real_world`**: tóm tắt tiếng Việt, 3–5 câu hỏi, đánh dấu vị trí các từ của bài.
4. **Admin duyệt** rồi mới hiển thị cho học viên.
5. **Cron hằng tuần kiểm tra lại**: link còn sống không (HTTP 200), video còn nhúng được không. Link hỏng thì ẩn và báo cho admin.

**Bản quyền:**
- Chỉ lưu **tiêu đề, nguồn, ngày đăng, link, tóm tắt tự viết và vài trích dẫn ngắn**. **Không sao chép toàn văn bài báo.**
- Video phát qua trình nhúng chính thức của YouTube (có thể đặt giây bắt đầu và kết thúc).

```
lesson_resources (id, lesson_id, kind: article|video|link, url, title, source_domain, lang,
                  published_at, video_id, start_s, end_s, summary_vi, vocab_hits JSONB,
                  coverage, difficulty, status: candidate|approved|rejected|broken,
                  last_checked_at, approved_by)
source_allowlist (domain, lang, kind, note)
```

---

## 5. Kiểm chứng tính đúng đắn của dữ liệu

Nội dung do AI sinh **không bao giờ được xuất bản thẳng**. Mỗi mục phải qua 5 lớp kiểm tra. Mục bị gắn cờ sẽ vào **hàng chờ kiểm duyệt** trên web admin.

| Lớp | Kiểm tra gì | Công cụ | Khi nào |
|---|---|---|---|
| 1. Cấu trúc | Đủ trường; chỉ số đáp án nằm trong danh sách lựa chọn; trắc nghiệm có **đúng 1** đáp án đúng; đáp án `arrange` là hoán vị hợp lệ; không trùng lựa chọn; độ dài hợp lý | Pydantic validator | Mỗi lần lưu |
| 2. Ngôn ngữ (tự động) | Pinyin khớp chữ Hán (chữ đa âm thì gắn cờ chứ không báo sai); romanization tiếng Hàn; chính tả tiếng Anh; từ có nằm trong danh sách từ của cấp không (HSK 3.0, danh sách từ cho người học của Viện Quốc ngữ Hàn Quốc, CEFR-J); nghĩa tiếng Việt không rỗng | `pypinyin`, `jieba`, thư viện romanize, `wordfreq`, bảng `level_wordlists` | Sau khi sinh |
| 3. Kiểm tra chéo bằng AI | Một lượt Grok thứ hai, prompt khác, đóng vai "người duyệt": dịch có đúng không, văn phong có hợp tình huống (khách sạn phải lịch sự) không, đáp án sai có thật sự sai không | Grok, trả về JSON theo schema | Sau khi sinh |
| 4. Kiểm tra vòng audio | Sinh TTS → chạy STT ngược lại → so với văn bản gốc. Bắt được lỗi TTS đọc sai chữ đa âm (ví dụ 行 háng/xíng) | x.ai TTS + STT | Khi tạo audio |
| 5. Người duyệt | Biên tập viên (nên là người bản ngữ hoặc giáo viên) duyệt **100% cấp 1–2** lúc đầu; sau đó duyệt mẫu ngẫu nhiên khoảng 20% cộng **toàn bộ mục bị gắn cờ** | Hàng chờ kiểm duyệt trên web admin | Trước khi xuất bản |

**Sau khi xuất bản, dữ liệu học thật tiếp tục được dùng để kiểm chứng:**
- Nút **Báo lỗi** ở từng bước → bảng `feedback` có `step_id` → bước đó tự động vào hàng chờ.
- Bước có **tỷ lệ làm đúng bất thường** (dưới 30% hoặc trên 98% khi có ít nhất 50 lượt làm) → gắn cờ "có thể sai đáp án / quá dễ".
- Điểm phát âm trung bình của một câu thấp hơn hẳn các câu cùng cấp → có thể audio mẫu hoặc văn bản sai.

**Cần chuẩn bị gì để kiểm chứng:**
1. Danh sách từ theo cấp cho 3 ngôn ngữ, có giấy phép dùng phù hợp, nhập vào bảng `level_wordlists`.
2. Ít nhất 1 người duyệt có trình độ cho mỗi ngôn ngữ.
3. Bộ **"đáp án vàng"**: khoảng 50 bài viết tay, đã kiểm chứng. Dùng để đo chất lượng mỗi khi đổi prompt hoặc model (xem TESTING.md).
4. Danh sách nguồn báo được phép (`source_allowlist`).
5. Mỗi mục lưu lịch sử `version` và `reviewed_by` để truy vết ai duyệt cái gì.

```
content_flags (id, target_type: step|vocab|resource, target_id, source: validator|ai_review|tts_roundtrip|user_report|stats,
               rule, severity: info|warn|error, detail JSONB, status: open|fixed|dismissed, resolved_by, created_at)
```

---

## 6. Góp ý (feedback)

Học viên gửi góp ý từ trang Góp ý, hoặc từ nút Báo lỗi trong bài học (tự đính kèm khóa học, bài, bước).

```
feedback (id, user_id, type: content_error|feature|bug|other, rating 1..5 NULL, message,
          course_id NULL, lesson_id NULL, step_id NULL, page, app_version, user_agent,
          status: new|in_progress|resolved|wont_fix, admin_note, resolved_by, created_at, updated_at)
INDEX (status, created_at DESC), INDEX (lesson_id)
```

- Giới hạn 10 góp ý mỗi người mỗi ngày (Upstash Redis).
- Nội dung góp ý được escape khi hiển thị ở web admin.
- Góp ý loại `content_error` tạo luôn một dòng `content_flags`.

---

## 7. Thống kê tuần và nền cho tính năng gợi ý

Học viên và admin xem cùng một bộ số liệu: tuần này so với tuần trước, theo 5 kỹ năng (từ vựng, ngữ pháp, giao tiếp, thực tế, phát âm).

**Không tính lại từ đầu mỗi lần mở trang.** Mỗi lượt làm bài sẽ cộng dồn (upsert) vào bảng ngày:

```
attempts          (id, user_id, lesson_id, step_id, skill, type, is_correct, score, duration_ms, created_at)
                  INDEX (user_id, created_at)                -- partition theo tháng khi lớn
user_daily_stats  (user_id, day, skill, attempts, correct, score_sum, minutes, new_items)
                  PRIMARY KEY (user_id, day, skill)          -- upsert O(1) mỗi lượt làm bài
admin_daily_stats (day, course_id, skill, active_users, attempts, correct, lessons_completed)   -- Cron tổng hợp lúc 00:10
user_item_mastery (user_id, item_type, item_id, mastery, last_seen, due_at)                      -- FSRS + nền cho gợi ý
```

- Trang "Tiến độ" của học viên đọc tối đa 14 ngày × 5 kỹ năng = **70 dòng**.
- Gợi ý sau này: dùng `user_item_mastery` + `user_daily_stats` để chọn kỹ năng yếu nhất, rồi đề xuất bài hoặc tài liệu tương ứng (bắt đầu bằng luật đơn giản, sau đó mới tới mô hình).

---

## 8. Hiệu năng

### 8.1 Độ phức tạp các thao tác chính
n = số dòng trong bảng, k = số dòng trả về.

| Thao tác | Cách làm | Thời gian | Bộ nhớ / dung lượng |
|---|---|---|---|
| Danh sách 15 khóa | Cache Redis 5 phút | O(1) khi có cache; O(15) khi không | Vài KB |
| Mở 1 bài học | Tìm theo khóa chính, `content` JSONB | O(log n) | Khoảng 20–60 KB JSON mỗi bài |
| Chấm bài tự động (trắc nghiệm, ghép cặp, sắp xếp, chính tả) | Chạy trên trình duyệt, server kiểm lại khi lưu | O(m), m = số lựa chọn hoặc ký tự, rất nhỏ | O(m) |
| Lưu 1 lượt làm bài | INSERT `attempts` + UPSERT `user_daily_stats` trong 1 transaction | O(log n) | Khoảng 150–250 byte mỗi dòng |
| Trang tiến độ của học viên | Đọc `user_daily_stats` 14 ngày | O(log n + 70) | 70 dòng |
| Ôn tập đến hạn | `INDEX (user_id, due_at)` | O(log n + k) | k ≤ 50 |
| Thống kê cho admin | Đọc `admin_daily_stats` (đã tổng hợp sẵn) | O(log n + số ngày × số khóa) | Nhỏ |
| Danh sách góp ý (admin) | Phân trang theo con trỏ `(status, created_at)` | O(log n + trang) | 1 trang |
| Kiểm tra trùng từ vựng (pgvector HNSW) | Tìm láng giềng gần đúng | Khoảng O(log N) | Khoảng 6 KB mỗi vector 1536 chiều |
| Tính `coverage` của tài liệu | Tách từ + so với tập từ của bài (hash set) | O(T + V), T = số token, V = số từ của bài | O(V) |

Ước lượng dung lượng: một học viên chăm chỉ làm khoảng 300 lượt/tuần → khoảng 15.000 dòng/năm → **khoảng 3–4 MB/người/năm** kể cả index. 10.000 học viên → khoảng 35 GB/năm; khi đó partition bảng `attempts` theo tháng và chuyển dữ liệu cũ sang lưu trữ rẻ hơn. Nội dung 15 khóa (khoảng 900 bài) dưới 100 MB.

### 8.2 Thời gian phản hồi mục tiêu

Đây là mục tiêu, **không phải số đã đo**. Sẽ đo thật bằng test hiệu năng (TESTING.md) và Vercel Analytics.

| Loại request | Mục tiêu p95 | Ghi chú |
|---|---|---|
| API thường (danh sách, mở bài, lưu kết quả), function đang ấm | < 200 ms | DB ở cùng region với function (ví dụ cả hai ở Singapore) |
| API thường, cold start | < 2,5 s | Giảm bằng cách import thư viện nặng khi cần (lazy import) |
| Audio mẫu | < 300 ms bắt đầu phát | Phát từ CDN, đã sinh sẵn |
| **Chấm phát âm** (bản ghi 2–8 s) | **< 3 s** | Phần lớn là thời gian Azure xử lý. Nhận xét tạo bằng luật nên không cộng thêm |
| "Giải thích thêm" bằng Grok | Chữ đầu tiên hiện ra < 2 s | Trả về dạng stream, giới hạn 150 token |
| AI sinh 1 bài (job nền) | 1–3 phút | Mỗi bài một job QStash, chạy song song khoảng 5 job |
| AI sinh 1 khóa (60 bài + kiểm tra + TTS) | 20–60 phút | Admin theo dõi tiến độ, nhận thông báo khi xong |

### 8.3 Cách giữ nhanh
- Mọi truy vấn có index phù hợp. Test kiểm tra không có lỗi N+1 query (đếm số query mỗi request).
- Nội dung bài (JSONB) cache theo `lesson_id + version`, có ETag; trình duyệt cache được.
- Không gọi LLM trong luồng học bình thường. Chỉ chấm phát âm gọi Azure.
- Giới hạn lượt dùng: tối đa 200 lượt chấm phát âm mỗi người mỗi ngày (Redis). Ghi chi phí vào `ai_usage`.

---

## 9. Mô hình dữ liệu (tổng hợp)

```
languages, domains, courses, levels, lessons(content JSONB, version, status)
vocab_items, grammar_points, lesson_vocab, lesson_grammar
lesson_resources, source_allowlist, level_wordlists
users(role: learner|editor|admin), enrollments, lesson_progress
attempts, speech_attempts(score JSONB, no audio by default)
user_daily_stats, admin_daily_stats, user_item_mastery
feedback, content_flags, ai_jobs, ai_usage, audit_log
```

---

## 10. Cấu trúc repo

```
apps/
  web/            React — học viên: trang chủ, khóa học, lộ trình, bài học, tiến độ, góp ý, hồ sơ
  admin/          React — quản trị: tổng quan, khóa học & soạn bài, tạo bằng AI, kiểm duyệt,
                  tài liệu thực tế, học viên, góp ý
  api/
    api/index.py           entrypoint cho Vercel (FastAPI app)
    app/modules/           auth, catalog, learning, speech, progress, stats, feedback, resources, admin, jobs, cron
    app/ai/                xai.py, azure_speech.py, prompts/, schemas/
    app/validation/        validator nội dung (mục 5)
    migrations/            Alembic (chạy ở CI, không chạy trong function)
    tests/                 xem TESTING.md
packages/
  ui/              token màu, component dùng chung
  api-client/      client axios + type sinh từ OpenAPI
vercel.json (mỗi app), .env.example
```

---

## 11. Lộ trình

| Giai đoạn | Nội dung |
|---|---|
| MVP | 2 web + API trên Vercel; 15 khóa; 13 dạng bài tự chấm; tiến độ tuần; góp ý và báo lỗi; admin soạn bài thủ công; validator lớp 1–2 |
| 2 | AI sinh nội dung + kiểm tra chéo + kiểm tra vòng audio; hàng chờ kiểm duyệt; chấm phát âm từ/câu (Azure); tài liệu thực tế (YouTube, RSS) |
| 3 | Gợi ý bài học theo điểm yếu; ôn tập FSRS đầy đủ; thống kê nâng cao cho admin |
| 4 | Hội thoại với AI (chữ rồi tới giọng nói, có thể tách service riêng), gói trả phí, app di động |

---

### Nguồn đã kiểm tra
- [Vercel – Giới hạn Functions](https://vercel.com/docs/functions/limitations)
- [Vercel – Cấu hình thời gian chạy (FastAPI build thành 1 function)](https://vercel.com/docs/functions/configuring-functions/duration)
- [Vercel – Postgres đã chuyển sang Marketplace / Neon](https://vercel.com/docs/postgres)
- [Neon – Cách kết nối từ Vercel](https://neon.com/docs/guides/vercel-connection-methods)
- [Neon – Connection pooling cho serverless](https://neon.com/docs/guides/serverless-connection-pooling)
- [Azure – Ngôn ngữ hỗ trợ chấm phát âm](https://learn.microsoft.com/azure/ai-services/speech-service/language-support?tabs=pronunciation-assessment)
- [x.ai – Text to speech](https://docs.x.ai/developers/model-capabilities/audio/text-to-speech)
