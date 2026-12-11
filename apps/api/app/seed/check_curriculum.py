"""Kiểm tra nội dung chương trình học trước khi seed.

    uv run python -m app.seed.check_curriculum              # tất cả
    uv run python -m app.seed.check_curriculum zh hotel     # một khóa
    uv run python -m app.seed.check_curriculum zh hotel 3   # một cấp

Báo lỗi (error) và cảnh báo (warn); thoát mã 1 nếu có lỗi.
"""

import json
import sys
from collections import Counter

from app.content.validation import validate_lesson
from app.seed import curriculum
from app.seed.syllabus import LESSONS_PER_LEVEL, SYLLABUS, planned

LANGS = ("en", "zh", "ko")
MIN_STEPS, MAX_STEPS = 14, 30
NEEDS_READING = {"zh", "ko"}


def _extra_checks(lesson: dict, lang: str, level: int) -> list[str]:
    out: list[str] = []
    steps = lesson.get("steps", [])
    if not (MIN_STEPS <= len(steps) <= MAX_STEPS):
        out.append(f"số bước {len(steps)} (cần {MIN_STEPS}–{MAX_STEPS})")
    types = Counter(s.get("type") for s in steps)
    for t, n in {"vocab_card": 4, "grammar_card": 1, "listen_dialogue": 1, "convo_choice": 1, "pron_sentence": 1}.items():
        if types[t] < n:
            out.append(f"cần ít nhất {n} bước {t}")
    for t in ("real_world", "image_choice"):
        if types[t]:
            out.append(f"không dùng bước {t} trong nội dung seed")
    if not lesson.get("title") or not lesson.get("objectives_vi"):
        out.append("thiếu title/objectives_vi")
    for s in steps:
        sid = s.get("id")
        if s.get("type") == "arrange":
            want = "" if lang == "zh" else " "
            if s.get("joiner", "") != want:
                out.append(f"{sid}: arrange.joiner phải là {want!r} với {lang}")
        if lang in NEEDS_READING:
            if s.get("type") == "vocab_card" and not s.get("reading"):
                out.append(f"{sid}: vocab_card thiếu reading")
            if s.get("type") in ("pron_word", "pron_sentence") and not s.get("reading"):
                out.append(f"{sid}: {s['type']} thiếu reading")
            if s.get("type") == "listen_dialogue" and any(not ln.get("reading") for ln in s.get("lines", [])):
                out.append(f"{sid}: listen_dialogue có câu thiếu reading")
            if s.get("type") == "convo_choice" and any(not t.get("partner", {}).get("reading") for t in s.get("turns", [])):
                out.append(f"{sid}: convo_choice có lượt thiếu reading")
        if lang == "en" and s.get("type") == "vocab_card" and not s.get("reading", "").startswith("/"):
            out.append(f"{sid}: vocab_card tiếng Anh cần phiên âm IPA dạng /.../")
    answers = [s.get("answer") for s in steps if isinstance(s.get("answer"), int)]
    if len(answers) >= 5 and len(set(answers)) == 1:
        out.append("mọi câu trắc nghiệm đều cùng vị trí đáp án — hãy xáo vị trí đáp án đúng")
    return out


def check(lang: str, domain: str, level: int) -> tuple[int, int]:
    errors = warns = 0
    label = f"{lang}/{domain}/level{level}"
    p = curriculum.path_of(lang, domain, level)
    want = planned(domain, level)
    if not p.exists():
        print(f"[MISSING] {label}: chưa có file ({len(want)} bài)")
        return 1, 0
    try:
        lessons = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"[ERROR] {label}: JSON hỏng — {e}")
        return 1, 0
    if len(lessons) != len(want):
        print(f"[ERROR] {label}: có {len(lessons)} bài, cần {len(want)} ({', '.join(want)})")
        errors += 1
    for i, lesson in enumerate(lessons, start=1):
        name = f"{label} #{i} {lesson.get('title', '?')}"
        for f in validate_lesson({"steps": lesson.get("steps", [])}, lang, level):
            if f.severity in ("error", "warn"):
                print(f"[{f.severity.upper()}] {name} / {f.step_id}: {f.message}")
                errors += f.severity == "error"
                warns += f.severity == "warn"
        for msg in _extra_checks(lesson, lang, level):
            print(f"[ERROR] {name}: {msg}")
            errors += 1
    return errors, warns


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    langs = [argv[0]] if argv[:1] else list(LANGS)
    domains = [argv[1]] if argv[1:2] else list(SYLLABUS)
    levels = [int(argv[2])] if argv[2:3] else list(range(1, 6))
    total_e = total_w = 0
    for lang in langs:
        for d in domains:
            for lv in levels:
                e, w = check(lang, d, lv)
                total_e += e
                total_w += w
    print(f"Tổng: {total_e} lỗi, {total_w} cảnh báo")
    return 1 if total_e else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
