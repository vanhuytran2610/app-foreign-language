# Hướng dẫn soạn nội dung chương trình học

Đây là bộ quy tắc chung để soạn bài cho 15 khóa (3 ngôn ngữ × 5 lĩnh vực). Ai soạn bài, dù là người hay AI, đều làm theo file này.

## Bài học lưu ở đâu

- Danh sách chủ đề bài nằm trong `app/seed/syllabus.py`, gồm 5 lĩnh vực × 5 cấp × 4 bài. Hàm `planned(domain, level)` cho biết những chủ đề cần soạn.
- Bài có ghi `(có sẵn)` là bài mẫu đã có trong `app/seed/lessons_<lang>.py`. Không soạn lại bài này. Riêng cấp 1 của `comm` và `hotel`, file JSON chỉ chứa 3 bài (bài 2–4).
- Mỗi cấp của mỗi khóa là một file: `app/seed/curriculum/<lang>/<domain>/level<N>.json`. Trong đó:
  - `lang` là `en`, `zh` hoặc `ko`.
  - `domain` là `comm`, `office`, `hotel`, `restaurant` hoặc `it`.
- File là một mảng JSON, mỗi phần tử là một bài. Thứ tự bài phải theo đúng thứ tự trong syllabus:

```json
[
  {
    "title": "Tên bài (tiếng Việt, ngắn gọn, đúng chủ đề trong syllabus)",
    "objectives_vi": "1–2 câu: sau bài này người học làm được gì.",
    "est_minutes": 12,
    "steps": [ ... ]
  }
]
```

- `est_minutes` tăng dần theo cấp: cấp 1–2 khoảng 10–12 phút, cấp 3 khoảng 14, cấp 4 khoảng 16, cấp 5 khoảng 18.
- Kiểm tra bằng lệnh `uv run python -m app.seed.check_curriculum <lang> <domain> [level]`, chạy trong thư mục `apps/api`. Bài phải đạt **0 lỗi, 0 cảnh báo**.

## Người học

- Người học là người Việt. Mọi chữ giải thích (`*_vi`, `meaning_vi`, `q`, đáp án dịch nghĩa) viết bằng tiếng Việt tự nhiên, có dấu.
- Người học học để **đi làm thật** trong lĩnh vực của khóa: lễ tân, phục vụ, nhân viên văn phòng, kỹ sư IT... Vì vậy tình huống, tên người, con số và giá cả phải sát thực tế.
- Vai của người học là nhân viên phục vụ khách nước ngoài, không phải khách. Ngoại lệ là khóa `comm`: ở đó người học là người tự giao tiếp hằng ngày.

## Độ khó theo cấp

| Cấp | Tên | en | zh | ko | Câu và hội thoại |
|---|---|---|---|---|---|
| 1 | Nhập môn | A1 | HSK 1–2 | TOPIK 1 | Câu 3–8 từ; hội thoại 4–6 câu; mẫu câu cố định |
| 2 | Cơ bản | A2 | HSK 2–3 | TOPIK 2 | Câu ngắn có liên từ đơn giản; hội thoại 6–8 câu |
| 3 | Sơ trung cấp | B1 | HSK 3–4 | TOPIK 3 | Giải thích, hỏi chi tiết; hội thoại 8–10 câu |
| 4 | Trung cấp | B2 | HSK 4–5 | TOPIK 4 | Phàn nàn, thương lượng, giải pháp, lịch sự gián tiếp; hội thoại 8–12 câu |
| 5 | Vận dụng | C1 | HSK 5–6 | TOPIK 5 | Văn phong trang trọng, lập luận, thuật ngữ nghề; hội thoại 10–12 câu |

Quy tắc khi lên cấp:

- Từ vựng và ngữ pháp phải **mới so với các cấp và bài trước** trong cùng khóa. Không lặp lại thẻ từ đã dạy. Được phép dùng lại từ cũ trong câu ví dụ.
- Ngữ pháp đi theo trình tự chuẩn của giáo trình từng ngôn ngữ:
  - **zh**: 是/有/在 → 了/过/着 → 把/被 → bổ ngữ kết quả, bổ ngữ xu hướng → 虽然…但是, 既…又…, 一旦… → văn viết như 鉴于, 予以, 就…而言.
  - **ko**: -아요/어요, -습니다 → -고 싶다, -(으)ㄹ게요, -(으)세요 → -(으)니까, -는데, -아/어야 하다 → -(으)ㄴ/는 편이다, -더라고요, gián tiếp -다고 하다 → -(으)ㄴ/는 바, -기 마련이다, kính ngữ khách hàng nâng cao.
  - **en**: present simple, can → past, going to, could/would → present perfect, conditionals 1, passive → conditionals 2/3, reported speech, softeners → hedging, inversion, formal register.

## Cấu trúc một bài: 16–22 bước, theo thứ tự này

1. **4–7 `vocab_card`**: từ hoặc cụm từ cốt lõi của chủ đề. Mỗi thẻ có `example` là một câu thật trong tình huống nghề.
2. **1 `pron_word`**: một từ vừa học mà người Việt hay phát âm sai.
3. **1 `match_pairs`**: 4–6 cặp, gồm từ vừa học và nghĩa tiếng Việt.
4. **1–2 `listen_choose`**: nghe một từ hoặc câu ngắn, chọn nghĩa tiếng Việt.
5. **1 `tone_pick`**, là bước luyện phân biệt âm:
   - **zh**: chọn đúng thanh điệu. `display` là chữ Hán, `options` là 4 phiên âm của cùng âm tiết với 4 thanh khác nhau.
   - **ko**: phân biệt phụ âm thường, căng và bật hơi (ㄱ/ㄲ/ㅋ, ㄷ/ㄸ/ㅌ, ㅂ/ㅃ/ㅍ, ㅈ/ㅉ/ㅊ, ㅅ/ㅆ) hoặc nguyên âm khó (ㅓ/ㅗ, ㅐ/ㅔ, ㅡ/ㅜ). Đặt `display: "Nghe và chọn chữ bạn nghe được"`.
   - **en**: cặp tối thiểu (minimal pair) như ship/sheep, live/leave, light/right, thin/sin, work/walk; âm cuối; trọng âm. Đặt `display: "Nghe và chọn từ bạn nghe được"`.
   - Luôn có `hint_vi` giải thích cách phân biệt.
6. **1–2 `grammar_card`**: 2–4 ví dụ đúng ngữ cảnh. `note_vi` nêu lỗi người Việt hay mắc hoặc sắc thái lịch sự.
7. **1–2 `fill_blank`** và **1–2 `arrange`**: luyện đúng điểm ngữ pháp vừa học.
   - `arrange` dùng `joiner`: `""` cho zh, `" "` cho en và ko.
   - Dấu câu dính vào token cuối, ví dụ `"주세요."`.
8. **1 `listen_dialogue`**: hội thoại tình huống nghề, độ dài theo cấp, có 2–4 câu hỏi hiểu.
9. **1–2 `situation_choice`**: tình huống mô tả bằng tiếng Việt, chọn câu nói phù hợp. Có `explain_vi`.
10. **1 `convo_choice`**: 3–5 lượt. Người học đóng vai nhân viên, đặt `role_vi` cho rõ.
    - Phương án sai nên **hợp lý về ngữ pháp nhưng sai ngữ cảnh hoặc thiếu lịch sự**. Đừng dùng câu vô nghĩa.
    - Có `why_vi` giải thích.
11. **1 `dictation`**: nghe và viết một từ hoặc cụm từ ngắn.
12. **1 `pron_sentence`**: câu mẫu quan trọng nhất của bài.

Quy tắc chung cho các bước:

- **Không dùng** bước `image_choice` và `real_world`.
- `id` không trùng nhau trong một bài. Đặt theo loại bước: `v1..v7`, `p1`, `m1`, `l1`, `l2`, `t1`, `g1`, `g2`, `f1`, `f2`, `a1`, `a2`, `d1`, `s1`, `s2`, `c1`, `dc1`, `ps1`.
- **Đáp án đúng phải nằm ở vị trí khác nhau**, trải đều 0/1/2/3 trong cả bài. Không để mọi câu đều có đáp án là 0.
- `options` không được trùng nhau, kể cả khi bỏ qua chữ hoa thường. Mỗi câu có 3–4 lựa chọn.
- Phương án nhiễu phải cùng loại với đáp án: nghĩa cùng trường từ vựng, câu cùng độ dài.

## Phiên âm (`reading`), bắt buộc với zh và ko

**zh: pinyin có dấu thanh**

- Viết theo từ, không theo từng chữ: `Qǐng chūshì nín de hùzhào.` Viết hoa chữ đầu câu và tên riêng.
- Thanh nhẹ không có dấu, ví dụ `xièxie`, `péngyou`.
- Biến điệu của 一 và 不 ghi theo cách đọc thực tế: `yíxià`, `bú shì`.
- Phiên âm phải khớp **từng chữ Hán** trong `text`, vì validator dùng pypinyin để đối chiếu.
- Số trong câu tiếng Trung **viết bằng chữ Hán** (八楼, 三百块), không viết số Ả Rập, để phiên âm khớp và TTS đọc đúng.
- Không đưa chữ Latin vào câu tiếng Trung, trừ thuật ngữ IT bắt buộc như `API`, `bug`. Nếu buộc phải dùng thì giữ nguyên chữ đó trong phần pinyin.
- Có chữ đa âm (行, 长, 还, 得, 了, 地, 重, 便, 觉...) thì dùng đúng âm theo nghĩa. Validator có thể ghi "heteronym", là mức info; mức này chấp nhận được nếu bạn chắc chắn mình đúng.

**ko: Romanization chuẩn (Revised Romanization)**

- Viết theo cách đọc có biến âm: `gamsahamnida`, `Gaeksireun palcheunge itseumnida.`
- Viết hoa chữ đầu câu.

**en**

- `reading` của `vocab_card` và `pron_word` là IPA kiểu Mỹ trong dấu gạch chéo: `/ˌrezərˈveɪʃn/`.
- Câu tiếng Anh không cần `reading`.

## `dictation`

- `answers` phải chứa chính `audio_text`.
- zh: thêm pinyin không dấu, viết liền và viết tách, ví dụ `["房卡", "fangka", "fang ka"]`.
- ko: thêm romanization, ví dụ `["여권", "yeogwon"]`.
- `display` dạng `"房卡 (fángkǎ)"`.

## Độ chính xác (quan trọng nhất)

- Chỉ dùng từ và cấu trúc **người bản xứ thật sự dùng** trong ngành, trong bối cảnh công việc hiện nay. Không dịch word-by-word từ tiếng Việt.
- Mức lịch sự đúng vai:
  - Nhân viên nói với khách: zh dùng 您, 请; ko dùng -(으)십니다, -(으)시겠어요?, -아/어 드릴게요; en dùng Could you / Would you like / I'm afraid.
  - Đồng nghiệp với nhau có thể bớt trang trọng.
- Giá cả, giờ giấc, đơn vị phải hợp lý theo nước dùng ngôn ngữ đó: zh dùng 元/块, ko dùng 원, en dùng $ hoặc £. Riêng bài "món Việt" thì giới thiệu cho khách nước ngoài.
- Nghĩa tiếng Việt chính xác, tự nhiên. `vi` của câu là bản dịch thoát ý, không dịch máy.
- Tên người đặt theo văn hóa ngôn ngữ đó: 王芳/李明, 김민수/박지은, Emma/David...
- Không dùng thương hiệu thật hoặc người thật. Không đưa nội dung nhạy cảm.

## Giới hạn kỹ thuật (schema)

- Văn bản tối đa 600 ký tự.
- `pron_word.text` tối đa 40 ký tự, `pron_sentence.text` tối đa 200 ký tự.
- `match_pairs`: 3–6 cặp, vế trái và vế phải đều không trùng nhau.
- `listen_dialogue`: 2–12 câu, 1–4 câu hỏi. `speaker` tối đa 30 ký tự.
- `convo_choice`: 2–6 lượt, mỗi lượt 2–4 lựa chọn.
- `arrange`: 2–10 token. `answer` là hoán vị của các chỉ số token, sao cho ghép theo `answer` ra câu đúng.
- `fill_blank`: phải có `before` hoặc `after`. Câu ghép từ `before` + đáp án + `after` phải đúng ngữ pháp.
- Mỗi bài tối đa 30 bước.
- Không thêm trường ngoài schema (`schema` dùng `extra=forbid`). Tham khảo `app/content/schemas.py` và bài mẫu trong `app/seed/lessons_<lang>.py`.
