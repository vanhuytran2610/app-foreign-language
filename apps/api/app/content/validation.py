"""Kiểm chứng nội dung lớp 1–2 (cấu trúc + ngôn ngữ). Trả về danh sách cờ; không ghi DB.

severity: error (chặn xuất bản cho tới khi sửa/bỏ qua) | warn | info
"""

import re
from dataclasses import asdict, dataclass, field

from pydantic import ValidationError
from pypinyin import Style, pinyin

from app.content.grading import normalize
from app.content.schemas import LessonContent

HAN = re.compile(r"[一-鿿]")
HANGUL = re.compile(r"[가-힣]")
LATIN = re.compile(r"[A-Za-z]")
TONE_MARKS = str.maketrans("āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ", "aaaaeeeeiiiioooouuuuüüüü")
# Biến điệu hay gặp trong tài liệu dạy tiếng Trung: 一 / 不 đổi thanh theo chữ sau
SANDHI = {"一": {"yí", "yì", "yī"}, "不": {"bú", "bù"}}


@dataclass
class Flag:
    rule: str
    severity: str
    message: str
    step_id: str | None = None
    detail: dict = field(default_factory=dict)

    def dict(self):
        return asdict(self)


def _reading_norm(r: str) -> str:
    return re.sub(r"[^a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]", "", (r or "").lower().replace("v", "ü"))


def check_pinyin(text: str, reading: str) -> str | None:
    """Trả về None nếu khớp; 'heteronym' nếu khớp với cách đọc phụ của chữ đa âm; 'mismatch' nếu sai."""
    chars = [c for c in text if HAN.match(c)]
    if not chars or not reading:
        return None
    given = _reading_norm(reading)
    default = "".join(p[0] for p in pinyin("".join(chars), style=Style.TONE))
    if given == _reading_norm(default):
        return None
    cands: list[set[str]] = []
    phrase = pinyin("".join(chars), style=Style.TONE)
    hetero = pinyin("".join(chars), style=Style.TONE, heteronym=True)
    for ch, p, h in zip(chars, phrase, hetero):
        opts = {p[0], *h, *SANDHI.get(ch, set())}
        opts |= {o.translate(TONE_MARKS) for o in opts}  # cho phép thanh nhẹ (không dấu)
        cands.append({_reading_norm(o) for o in opts if o})
    # DP: given có ghép được từ các ứng viên theo thứ tự không
    reach = {0}
    for opts in cands:
        nxt = set()
        for pos in reach:
            for o in opts:
                if given.startswith(o, pos):
                    nxt.add(pos + len(o))
        if not nxt:
            return "mismatch"
        reach = nxt
    if len(given) not in reach:
        return "mismatch"
    # Khớp nhưng khác cách đọc mặc định: chữ đa âm, biến điệu hoặc thanh nhẹ
    plain = "".join(c.translate(TONE_MARKS) for c in given)
    if plain == _reading_norm(default).translate(TONE_MARKS):
        return None  # chỉ khác do biến điệu/thanh nhẹ
    return "heteronym"


def _target_texts(step: dict) -> list[tuple[str, str]]:
    """(tên trường, văn bản ngoại ngữ) để kiểm tra chữ viết."""
    t, out = step["type"], []
    add = lambda k, v: v and out.append((k, v))  # noqa: E731
    if t == "vocab_card":
        add("term", step["term"])
        if step.get("example"):
            add("example.text", step["example"]["text"])
    elif t in ("listen_choose", "dictation", "tone_pick"):
        add("audio_text", step["audio_text"])
    elif t in ("pron_word", "pron_sentence"):
        add("text", step["text"])
    elif t == "grammar_card":
        for i, e in enumerate(step["examples"]):
            add(f"examples[{i}].text", e["text"])
    elif t == "fill_blank":
        add("sentence", f"{step.get('before', '')}{step['options'][step['answer']]}{step.get('after', '')}")
    elif t == "arrange":
        add("tokens", (step.get("joiner") or "").join(step["tokens"]))
    elif t == "listen_dialogue":
        for i, ln in enumerate(step["lines"]):
            add(f"lines[{i}].text", ln["text"])
    elif t == "convo_choice":
        for i, tn in enumerate(step["turns"]):
            add(f"turns[{i}].partner", tn["partner"]["text"])
            add(f"turns[{i}].answer", tn["options"][tn["answer"]])
    elif t == "situation_choice":
        add("answer", step["options"][step["answer"]])
    return out


def _readings(step: dict) -> list[tuple[str, str, str]]:
    """(trường, văn bản, phiên âm) cần đối chiếu."""
    t, out = step["type"], []
    if t == "vocab_card":
        out.append(("reading", step["term"], step.get("reading", "")))
        if step.get("example"):
            out.append(("example.reading", step["example"]["text"], step["example"].get("reading", "")))
    elif t in ("pron_word", "pron_sentence"):
        out.append(("reading", step["text"], step.get("reading", "")))
    elif t == "grammar_card":
        out += [(f"examples[{i}].reading", e["text"], e.get("reading", "")) for i, e in enumerate(step["examples"])]
    elif t == "listen_dialogue":
        out += [(f"lines[{i}].reading", ln["text"], ln.get("reading", "")) for i, ln in enumerate(step["lines"])]
    elif t == "convo_choice":
        out += [(f"turns[{i}].partner.reading", tn["partner"]["text"], tn["partner"].get("reading", "")) for i, tn in enumerate(step["turns"])]
    return [x for x in out if x[2]]


def _script_ok(lang: str, text: str) -> bool:
    if lang == "zh":
        return bool(HAN.search(text))
    if lang == "ko":
        return bool(HANGUL.search(text))
    if lang == "en":
        return bool(LATIN.search(text)) and not HAN.search(text) and not HANGUL.search(text)
    return True


def validate_structure(content: dict) -> list[Flag]:
    try:
        LessonContent.model_validate(content)
        return []
    except ValidationError as e:
        flags = []
        for err in e.errors():
            loc = err["loc"]
            step_id = None
            if len(loc) >= 2 and loc[0] == "steps" and isinstance(loc[1], int):
                steps = content.get("steps") or []
                if loc[1] < len(steps) and isinstance(steps[loc[1]], dict):
                    step_id = steps[loc[1]].get("id")
            flags.append(Flag("schema", "error", f"{'.'.join(map(str, loc))}: {err['msg']}", step_id))
        return flags


def validate_lesson(content: dict, lang: str, level: int = 1, wordlist: dict[str, int] | None = None) -> list[Flag]:
    flags = validate_structure(content)
    if flags:
        return flags
    steps = content.get("steps", [])
    if not steps:
        return [Flag("empty_lesson", "error", "Bài học chưa có bước nào")]

    types = {s["type"] for s in steps}
    if "vocab_card" not in types:
        flags.append(Flag("no_vocab", "warn", "Bài học không có thẻ từ vựng nào"))
    if len(types) < 4:
        flags.append(Flag("low_variety", "info", f"Chỉ có {len(types)} dạng bài; nên có ít nhất 4–6 dạng"))

    for s in steps:
        sid = s["id"]
        for fld, text in _target_texts(s):
            if not _script_ok(lang, text):
                flags.append(Flag("wrong_script", "warn", f"{fld}: văn bản có vẻ không phải ngôn ngữ của khóa ({lang})", sid, {"text": text}))
        if lang == "zh":
            for fld, text, reading in _readings(s):
                res = check_pinyin(text, reading)
                if res == "mismatch":
                    expected = " ".join(p[0] for p in pinyin([c for c in text if HAN.match(c)], style=Style.TONE))
                    flags.append(Flag("reading_mismatch", "error", f"{fld}: phiên âm '{reading}' không khớp với '{text}' (gợi ý: {expected})", sid, {"text": text, "reading": reading, "suggest": expected}))
                elif res == "heteronym":
                    flags.append(Flag("heteronym", "info", f"{fld}: '{text}' có chữ đa âm, phiên âm khác cách đọc phổ biến — cần người duyệt xác nhận", sid, {"text": text, "reading": reading}))
        if s["type"] == "dictation":
            acc = {normalize(a) for a in s["answers"]}
            ok = normalize(s["audio_text"]) in acc
            if lang == "zh" and not ok:
                ok = normalize("".join(p[0] for p in pinyin(s["audio_text"], style=Style.NORMAL))) in acc
            if not ok:
                flags.append(Flag("dictation_answer", "warn", "Đáp án chính tả không chứa nội dung audio", sid))
        if s["type"] == "vocab_card" and wordlist:
            key = s["term"].lower()
            lv = wordlist.get(key)
            if lv is None:
                flags.append(Flag("not_in_wordlist", "info", f"'{s['term']}' không có trong danh sách từ theo cấp", sid))
            elif lv > level + 1:
                flags.append(Flag("above_level", "warn", f"'{s['term']}' thuộc cấp {lv}, bài ở cấp {level}", sid, {"word_level": lv}))
    return flags
