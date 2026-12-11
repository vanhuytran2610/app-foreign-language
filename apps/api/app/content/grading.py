"""Chấm bài phía server. Trình duyệt chấm trước để phản hồi ngay; server chấm lại khi lưu."""

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

PUNCT = re.compile(r"[\s　，。、！？；：,.!?;:'\"“”‘’()（）\-]+")


def normalize(text: str) -> str:
    """Bỏ dấu thanh (pinyin), dấu câu, khoảng trắng, chữ hoa. Giữ nguyên chữ Hán / Hangul."""
    t = unicodedata.normalize("NFD", text or "")
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    t = unicodedata.normalize("NFC", t)
    return PUNCT.sub("", t).lower()


@dataclass
class Grade:
    is_correct: bool | None  # None = bước không chấm (thẻ từ, thẻ ngữ pháp)
    score: float | None  # 0..1
    expected: Any = None


def _int(v) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _questions(qs: list[dict], answer) -> Grade:
    picks = answer if isinstance(answer, list) else [answer]
    right = sum(1 for q, p in zip(qs, picks) if _int(p) == q["answer"])
    return Grade(right == len(qs), right / len(qs), [q["answer"] for q in qs])


def grade_step(step: dict, answer: Any) -> Grade:
    t = step["type"]
    if t in ("vocab_card", "grammar_card"):
        return Grade(None, None)
    if t in ("listen_choose", "tone_pick", "fill_blank", "situation_choice", "image_choice"):
        ok = _int(answer) == step["answer"]
        return Grade(ok, 1.0 if ok else 0.0, step["answer"])
    if t == "arrange":
        order = [_int(x) for x in answer] if isinstance(answer, list) else []
        ok = order == step["answer"]
        return Grade(ok, 1.0 if ok else 0.0, step["answer"])
    if t == "dictation":
        typed = normalize(str(answer or ""))
        ok = bool(typed) and typed in {normalize(a) for a in step["answers"]}
        return Grade(ok, 1.0 if ok else 0.0, step["display"])
    if t == "match_pairs":
        mistakes = _int((answer or {}).get("mistakes") if isinstance(answer, dict) else answer) or 0
        mistakes = max(0, mistakes)
        return Grade(mistakes == 0, 1 / (1 + mistakes))
    if t in ("listen_dialogue", "real_world"):
        return _questions(step["questions"], answer)
    if t == "convo_choice":
        return _questions([{"answer": turn["answer"]} for turn in step["turns"]], answer)
    if t in ("pron_word", "pron_sentence"):
        raise ValueError("Bước phát âm được chấm qua /speech/assess")
    raise ValueError(f"Dạng bài không hỗ trợ: {t}")
