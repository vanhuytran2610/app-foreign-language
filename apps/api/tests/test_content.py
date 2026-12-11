"""Lớp 1–2: cấu trúc, chấm bài, kiểm tra ngôn ngữ. Không cần DB."""

import copy

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.content.grading import grade_step, normalize
from app.content.validation import check_pinyin, validate_lesson
from app.seed import lessons_en, lessons_ko, lessons_zh

ALL_SEED = [(lang, data) for lang, mod in (("zh", lessons_zh), ("en", lessons_en), ("ko", lessons_ko)) for items in mod.LESSONS.values() for data in items]


@pytest.mark.parametrize("lang,data", ALL_SEED, ids=[f"{lang}:{d['title']}" for lang, d in ALL_SEED])
def test_seed_lessons_have_no_errors(lang, data):
    flags = validate_lesson({"steps": data["steps"]}, lang, 1)
    assert [f for f in flags if f.severity in ("error", "warn")] == []


@pytest.mark.parametrize("typed,ok", [("房卡", True), ("fangka", True), ("Fáng kǎ", True), ("fang ka!", True), ("房间", False), ("", False)])
def test_dictation_normalization(typed, ok):
    step = {"type": "dictation", "answers": ["房卡", "fangka"], "display": "房卡"}
    assert grade_step(step, typed).is_correct is ok


def test_arrange_and_choice():
    arr = {"type": "arrange", "answer": [1, 3, 0, 2]}
    assert grade_step(arr, [1, 3, 0, 2]).is_correct
    assert not grade_step(arr, [0, 1, 2, 3]).is_correct
    assert not grade_step(arr, "rác").is_correct
    mcq = {"type": "listen_choose", "answer": 2}
    assert grade_step(mcq, "2").is_correct and not grade_step(mcq, None).is_correct


def test_partial_questions_and_match():
    convo = {"type": "convo_choice", "turns": [{"answer": 0}, {"answer": 1}, {"answer": 0}]}
    g = grade_step(convo, [0, 1, 2])
    assert not g.is_correct and g.score == pytest.approx(2 / 3)
    assert grade_step({"type": "match_pairs"}, {"mistakes": 0}).score == 1
    assert grade_step({"type": "match_pairs"}, {"mistakes": 3}).score == 0.25


def test_cards_are_not_graded():
    assert grade_step({"type": "vocab_card"}, None).is_correct is None


@given(st.text(max_size=40))
def test_normalize_is_idempotent(s):
    assert normalize(normalize(s)) == normalize(s)


@pytest.mark.parametrize("text,reading,expected", [
    ("护照", "hùzhào", None),
    ("护照", "hùzháo", "mismatch"),
    ("谢谢", "xièxie", None),  # thanh nhẹ
    ("一下", "yíxià", None),  # biến điệu 一
    ("银行", "yínxíng", "mismatch"),
    ("请出示您的护照", "Qǐng chūshì nín de hùzhào.", None),
])
def test_pinyin_check(text, reading, expected):
    assert check_pinyin(text, reading) == expected


def _zh():
    return copy.deepcopy({"steps": lessons_zh.HOTEL_CHECKIN["steps"]})


def test_wrong_pinyin_is_error_flag():
    c = _zh()
    c["steps"][0]["reading"] = "hǔzhào"
    flags = validate_lesson(c, "zh", 1)
    assert any(f.rule == "reading_mismatch" and f.step_id == "v1" and f.severity == "error" for f in flags)


def test_duplicate_options_and_bad_answer_index():
    c = _zh()
    l1 = next(s for s in c["steps"] if s["id"] == "l1")
    l1["options"] = ["thẻ phòng", "Thẻ phòng", "x"]
    f1 = next(s for s in c["steps"] if s["id"] == "f1")
    f1["answer"] = 9
    flags = validate_lesson(c, "zh", 1)
    assert {f.step_id for f in flags if f.rule == "schema"} == {"l1", "f1"}


def test_arrange_must_be_permutation_and_ids_unique():
    c = _zh()
    next(s for s in c["steps"] if s["id"] == "a1")["answer"] = [0, 0, 1, 2]
    assert "hoán vị" in " ".join(f.message for f in validate_lesson(c, "zh", 1))
    c = _zh()
    c["steps"].append(copy.deepcopy(c["steps"][0]))
    assert "trùng" in " ".join(f.message for f in validate_lesson(c, "zh", 1))


def test_wrong_script_and_level_wordlist():
    c = _zh()
    c["steps"][0]["term"] = "passport"
    c["steps"][0]["reading"] = ""
    flags = validate_lesson(c, "zh", 1, wordlist={"预订": 4})
    rules = {(f.rule, f.step_id) for f in flags}
    assert ("wrong_script", "v1") in rules and ("above_level", "v2") in rules


def test_dictation_answer_must_contain_audio():
    c = _zh()
    next(s for s in c["steps"] if s["id"] == "dc1")["answers"] = ["房间"]
    assert any(f.rule == "dictation_answer" for f in validate_lesson(c, "zh", 1))
