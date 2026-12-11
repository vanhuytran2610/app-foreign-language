"""Schema nội dung bài học: 15 dạng bài, phân biệt bằng trường `type`.

Dùng chung cho: API admin (lưu bài), kiểm tra output AI, chấm bài phía server.
Lỗi ở đây là lỗi cấu trúc (lớp 1) => không cho lưu. Các vấn đề "mềm" nằm ở validation.py.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SKILLS = ("vocab", "grammar", "conversation", "real_world", "pronunciation")

SKILL_OF = {
    "vocab_card": "vocab",
    "match_pairs": "vocab",
    "image_choice": "vocab",
    "listen_choose": "vocab",
    "dictation": "vocab",
    "tone_pick": "pronunciation",
    "pron_word": "pronunciation",
    "pron_sentence": "pronunciation",
    "grammar_card": "grammar",
    "fill_blank": "grammar",
    "arrange": "grammar",
    "listen_dialogue": "conversation",
    "situation_choice": "conversation",
    "convo_choice": "conversation",
    "real_world": "real_world",
}

STEP_LABEL_VI = {
    "vocab_card": "Thẻ từ vựng",
    "match_pairs": "Ghép cặp",
    "image_choice": "Nhìn hình chọn từ",
    "listen_choose": "Nghe và chọn",
    "dictation": "Nghe và viết",
    "tone_pick": "Phân biệt âm / thanh điệu",
    "pron_word": "Phát âm từ",
    "pron_sentence": "Phát âm câu",
    "grammar_card": "Thẻ ngữ pháp",
    "fill_blank": "Điền vào chỗ trống",
    "arrange": "Sắp xếp câu",
    "listen_dialogue": "Nghe tình huống",
    "situation_choice": "Chọn câu theo tình huống",
    "convo_choice": "Hội thoại tình huống",
    "real_world": "Tài liệu thực tế",
}


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Text = Annotated[str, Field(min_length=1, max_length=600)]


class Question(_M):
    q: Text
    options: list[Text] = Field(min_length=2, max_length=6)
    answer: int

    @model_validator(mode="after")
    def _check(self):
        _check_options(self.options, self.answer)
        return self


def _check_options(options: list[str], answer: int) -> None:
    if not 0 <= answer < len(options):
        raise ValueError(f"answer={answer} nằm ngoài danh sách {len(options)} lựa chọn")
    normalized = [o.strip().lower() for o in options]
    if len(set(normalized)) != len(normalized):
        raise ValueError("có lựa chọn trùng nhau")


class _Step(_M):
    id: Annotated[str, Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")]


class _Choice(_Step):
    options: list[Text] = Field(min_length=2, max_length=6)
    answer: int

    @model_validator(mode="after")
    def _check(self):
        _check_options(self.options, self.answer)
        return self


class Example(_M):
    text: Text
    reading: str = ""
    vi: Text


class VocabCard(_Step):
    type: Literal["vocab_card"]
    term: Annotated[str, Field(min_length=1, max_length=80)]
    reading: str = ""
    meaning_vi: Annotated[str, Field(min_length=1, max_length=200)]
    pos: str = ""
    example: Example | None = None


class Pair(_M):
    left: Text
    right: Text


class MatchPairs(_Step):
    type: Literal["match_pairs"]
    pairs: list[Pair] = Field(min_length=3, max_length=6)

    @field_validator("pairs")
    @classmethod
    def _uniq(cls, v: list[Pair]):
        if len({p.left for p in v}) != len(v) or len({p.right for p in v}) != len(v):
            raise ValueError("các vế trong ghép cặp phải khác nhau")
        return v


class ImageChoice(_Choice):
    type: Literal["image_choice"]
    image_url: Text
    prompt_vi: Text


class ListenChoose(_Choice):
    type: Literal["listen_choose"]
    audio_text: Text


class Dictation(_Step):
    type: Literal["dictation"]
    audio_text: Text
    answers: list[Text] = Field(min_length=1, max_length=5)  # các cách viết chấp nhận (chữ, pinyin không dấu...)
    display: Text  # hiển thị khi chấm: "房卡 (fángkǎ)"
    hint_vi: str = ""


class TonePick(_Choice):
    type: Literal["tone_pick"]
    display: Text  # chữ / từ hiển thị
    audio_text: Text
    hint_vi: str = ""


class PronWord(_Step):
    type: Literal["pron_word"]
    text: Annotated[str, Field(min_length=1, max_length=40)]
    reading: str = ""
    vi: Text


class PronSentence(_Step):
    type: Literal["pron_sentence"]
    text: Annotated[str, Field(min_length=1, max_length=200)]
    reading: str = ""
    vi: Text


class GrammarCard(_Step):
    type: Literal["grammar_card"]
    pattern: Text
    reading: str = ""
    usage_vi: Text
    examples: list[Example] = Field(min_length=1, max_length=5)
    note_vi: str = ""


class FillBlank(_Choice):
    type: Literal["fill_blank"]
    before: str = ""
    after: str = ""
    vi: Text

    @model_validator(mode="after")
    def _has_text(self):
        if not (self.before or self.after):
            raise ValueError("câu điền từ cần có phần trước hoặc sau chỗ trống")
        return self


class Arrange(_Step):
    type: Literal["arrange"]
    vi: Text
    tokens: list[Text] = Field(min_length=2, max_length=10)
    answer: list[int]
    joiner: str = ""  # "" cho tiếng Trung, " " cho tiếng Anh/Hàn

    @model_validator(mode="after")
    def _perm(self):
        if sorted(self.answer) != list(range(len(self.tokens))):
            raise ValueError("answer của arrange phải là hoán vị của các chỉ số token")
        return self


class Line(_M):
    speaker: Annotated[str, Field(min_length=1, max_length=30)]
    text: Text
    reading: str = ""
    vi: Text


class ListenDialogue(_Step):
    type: Literal["listen_dialogue"]
    title: Text
    lines: list[Line] = Field(min_length=2, max_length=12)
    questions: list[Question] = Field(min_length=1, max_length=4)


class SituationChoice(_Choice):
    type: Literal["situation_choice"]
    prompt_vi: Text
    explain_vi: str = ""


class Turn(_M):
    partner: Line
    options: list[Text] = Field(min_length=2, max_length=4)
    answer: int
    why_vi: str = ""

    @model_validator(mode="after")
    def _check(self):
        _check_options(self.options, self.answer)
        return self


class ConvoChoice(_Step):
    type: Literal["convo_choice"]
    title: Text
    role_vi: str = ""
    turns: list[Turn] = Field(min_length=2, max_length=6)


class RealWorld(_Step):
    type: Literal["real_world"]
    intro_vi: str = ""
    questions: list[Question] = Field(min_length=1, max_length=5)


Step = Annotated[
    VocabCard | MatchPairs | ImageChoice | ListenChoose | Dictation | TonePick | PronWord | PronSentence
    | GrammarCard | FillBlank | Arrange | ListenDialogue | SituationChoice | ConvoChoice | RealWorld,
    Field(discriminator="type"),
]


class LessonContent(_M):
    steps: list[Step] = Field(default_factory=list, max_length=40)

    @field_validator("steps")
    @classmethod
    def _unique_ids(cls, v):
        ids = [s.id for s in v]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            raise ValueError(f"id bước bị trùng: {', '.join(sorted(dup))}")
        return v


def skill_of(step_type: str) -> str:
    return SKILL_OF.get(step_type, "vocab")


def find_step(content: dict, step_id: str) -> dict | None:
    for s in content.get("steps", []):
        if s.get("id") == step_id:
            return s
    return None
