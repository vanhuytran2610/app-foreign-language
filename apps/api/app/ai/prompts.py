import json

LEVEL_NAMES = ["Nhập môn", "Cơ bản", "Sơ trung cấp", "Trung cấp", "Vận dụng"]

STEP_GUIDE = """Các dạng bước (trường `type`) và cấu trúc JSON bắt buộc:
- vocab_card: {id, type, term, reading, meaning_vi, pos, example:{text, reading, vi}}
- match_pairs: {id, type, pairs:[{left: từ ngoại ngữ, right: nghĩa tiếng Việt}] (3-6 cặp)}
- listen_choose: {id, type, audio_text, options:[nghĩa tiếng Việt...], answer: chỉ số đáp án đúng}
- dictation: {id, type, audio_text, answers:[các cách viết chấp nhận], display, hint_vi}
- tone_pick: {id, type, display, audio_text, options:[...], answer, hint_vi}  (tiếng Trung: chọn pinyin đúng thanh; tiếng Anh/Hàn: chọn từ phát âm đúng / phân biệt âm)
- pron_word: {id, type, text, reading, vi}
- pron_sentence: {id, type, text, reading, vi}  (câu ngắn ≤ 15 từ/chữ)
- grammar_card: {id, type, pattern, reading, usage_vi, examples:[{text, reading, vi}], note_vi}
- fill_blank: {id, type, before, after, vi, options:[...], answer}
- arrange: {id, type, vi, tokens:[...xáo trộn], answer:[thứ tự chỉ số tạo câu đúng], joiner: "" với tiếng Trung, " " với tiếng Anh/Hàn}
- listen_dialogue: {id, type, title, lines:[{speaker, text, reading, vi}], questions:[{q (tiếng Việt), options, answer}]}
- situation_choice: {id, type, prompt_vi, options:[câu ngoại ngữ], answer, explain_vi}
- convo_choice: {id, type, title, role_vi, turns:[{partner:{speaker, text, reading, vi}, options:[câu trả lời ngoại ngữ], answer, why_vi}] (2-4 lượt)}
Quy tắc: `answer` là chỉ số bắt đầu từ 0; các lựa chọn không trùng nhau; phương án sai phải hợp lý nhưng sai rõ ràng;
`reading` = pinyin có dấu thanh (tiếng Trung), romaja (tiếng Hàn), để "" với tiếng Anh; mọi giải thích bằng tiếng Việt;
id là chuỗi ngắn duy nhất như "v1", "g1", "d1"."""

SYSTEM_LESSON = (
    "Bạn là chuyên gia biên soạn giáo trình ngoại ngữ cho người Việt đi làm. "
    "Nội dung phải chính xác, tự nhiên như người bản ngữ dùng trong công việc thật, đúng cấp độ. "
    "Chỉ trả về JSON hợp lệ, không giải thích thêm."
)


def outline_prompt(lang_name: str, domain: str, level_pos: int, level_goal: str, count: int, existing: list[str], hint: str) -> str:
    return f"""Khóa học: {lang_name} — lĩnh vực {domain}. Cấp {level_pos} ({LEVEL_NAMES[level_pos - 1]}). Mục tiêu cấp: {level_goal or 'không có'}.
Bài đã có: {json.dumps(existing, ensure_ascii=False)}.
Gợi ý từ quản trị viên: {hint or 'không có'}.
Đề xuất {count} bài học MỚI tiếp theo, không trùng bài đã có, đi từ dễ đến khó, mỗi bài là một tình huống công việc cụ thể.
Trả về JSON: {{"lessons":[{{"title": "tiêu đề tiếng Việt ngắn", "objectives_vi": "1-2 câu mục tiêu", "situation": "mô tả tình huống"}}]}}"""


def lesson_prompt(lang_name: str, lang_code: str, domain: str, level_pos: int, title: str, objectives: str, situation: str) -> str:
    n_vocab = 4 + min(level_pos, 3)
    return f"""Soạn bài học "{title}" cho khóa {lang_name} ({lang_code}) — lĩnh vực {domain}, cấp {level_pos}/5 ({LEVEL_NAMES[level_pos - 1]}).
Mục tiêu: {objectives}. Tình huống: {situation}.

{STEP_GUIDE}

Yêu cầu bài học (12-16 bước, theo thứ tự hợp lý: học → luyện → vận dụng):
- {n_vocab} thẻ vocab_card cho từ vựng trọng tâm, sau đó match_pairs ôn lại các từ đó.
- 1 listen_choose, 1 dictation, 1 tone_pick, 1 pron_word, 1 pron_sentence.
- 1 grammar_card, 1 fill_blank, 1 arrange dùng mẫu ngữ pháp đó.
- 1 listen_dialogue (4-6 câu thoại, 2 câu hỏi), 1 situation_choice, 1 convo_choice (3 lượt).
- Không tạo bước real_world (tài liệu thực tế được gắn riêng).
Trả về JSON: {{"steps": [...]}}"""


def fix_prompt(errors: list[str]) -> str:
    return "JSON vừa rồi có lỗi cấu trúc, hãy sửa và trả lại TOÀN BỘ bài học:\n- " + "\n- ".join(errors[:20])


SYSTEM_REVIEW = (
    "Bạn là người hiệu đính giáo trình ngoại ngữ khó tính. Kiểm tra bài học JSON và chỉ ra lỗi thật sự: "
    "sai nghĩa tiếng Việt, câu ngoại ngữ không tự nhiên, phiên âm sai, đáp án sai hoặc có nhiều đáp án đúng, "
    "phương án nhiễu cũng đúng, sai cấp độ. Không bắt lỗi vụn vặt về văn phong. Chỉ trả JSON."
)


def review_prompt(lang_name: str, level_pos: int, content: dict) -> str:
    return f"""Ngôn ngữ: {lang_name}. Cấp {level_pos}/5.
Bài học: {json.dumps(content, ensure_ascii=False)}
Trả về JSON: {{"issues":[{{"step_id": "...", "severity": "error|warn", "message": "mô tả ngắn bằng tiếng Việt", "suggestion": "cách sửa"}}]}}  (mảng rỗng nếu không có lỗi)"""


def explain_prompt(lang_name: str, text: str, words: list[dict]) -> str:
    return f"""Học viên người Việt đọc câu {lang_name}: "{text}".
Kết quả chấm phát âm theo từng từ (điểm 0-100, loại lỗi): {json.dumps(words, ensure_ascii=False)}
Giải thích ngắn gọn (tối đa 120 từ, tiếng Việt) cách sửa các từ bị điểm thấp: khẩu hình, vị trí lưỡi, thanh điệu/trọng âm, mẹo luyện. Không lặp lại điểm số."""


def resource_questions_prompt(lang_name: str, title: str, excerpt: str, vocab: list[str]) -> str:
    return f"""Tài liệu thực tế ({lang_name}): "{title}".
Trích đoạn: {excerpt}
Từ vựng của bài: {json.dumps(vocab, ensure_ascii=False)}
Viết 2-3 câu hỏi đọc hiểu trắc nghiệm bằng tiếng Việt dựa CHỈ trên trích đoạn, ưu tiên câu hỏi dùng từ vựng của bài.
Trả về JSON: {{"intro_vi": "1 câu giới thiệu", "questions":[{{"q": "...", "options": ["..",".."], "answer": 0}}]}}"""
