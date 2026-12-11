"""Chấm phát âm. PRON_PROVIDER = auto | xai | azure | mock

- xai  : Grok STT nhận dạng câu học viên nói rồi so với câu mẫu (đúng/sai/thiếu/thừa từng chữ;
         tiếng Trung kiểm tra thêm thanh điệu qua pinyin). Dùng chung credits x.ai.
         Hạn chế: STT không trả điểm phát âm/độ tin cậy → không chấm được mức độ chuẩn của từng âm.
- azure: Azure Pronunciation Assessment — điểm tới từng âm vị, chính xác hơn.
- auto : azure nếu có AZURE_SPEECH_KEY, không thì xai nếu có XAI_API_KEY, không thì mock (chỉ dev/test).
Nhận xét tiếng Việt sinh bằng luật, không gọi LLM.
"""

import base64
import difflib
import hashlib
import io
import json
import wave
from dataclasses import dataclass, field

import httpx

from app.config import get_settings


class SpeechError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


@dataclass
class WordScore:
    word: str
    accuracy: float
    error: str = "None"  # None | Mispronunciation | Omission | Insertion | UnexpectedBreak | MissingBreak | Monotone


@dataclass
class Assessment:
    provider: str
    overall: float
    accuracy: float
    fluency: float
    completeness: float
    recognized: str
    words: list[WordScore] = field(default_factory=list)
    feedback_vi: str = ""


def wav_seconds(audio: bytes) -> float:
    try:
        with wave.open(io.BytesIO(audio)) as w:
            return w.getnframes() / float(w.getframerate())
    except (wave.Error, EOFError):
        raise SpeechError("File ghi âm không phải WAV hợp lệ", 422) from None


async def assess(audio: bytes, reference: str, locale: str, transport: httpx.AsyncBaseTransport | None = None) -> Assessment:
    s = get_settings()
    secs = wav_seconds(audio)
    if secs < 0.3:
        raise SpeechError("Bản ghi quá ngắn, hãy nói lại", 422)
    if secs > 30:
        raise SpeechError("Bản ghi dài quá 30 giây", 422)
    provider = s.pron_provider
    if provider == "auto":
        provider = "azure" if s.azure_speech_key else "xai" if s.xai_api_key else "mock"
    if provider == "xai":
        return await assess_xai(audio, reference, locale, transport)
    if provider == "mock" or not s.azure_speech_key:
        if s.is_prod:
            raise SpeechError("Chưa cấu hình dịch vụ chấm phát âm", 503)
        return _mock(audio, reference, locale)

    cfg = {"ReferenceText": reference, "GradingSystem": "HundredMark", "Granularity": "Phoneme", "Dimension": "Comprehensive", "EnableMiscue": True}
    headers = {
        "Ocp-Apim-Subscription-Key": s.azure_speech_key,
        "Content-Type": "audio/wav; codecs=audio/pcm; samplerate=16000",
        "Accept": "application/json",
        "Pronunciation-Assessment": base64.b64encode(json.dumps(cfg).encode()).decode(),
    }
    url = f"https://{s.azure_speech_region}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1"
    async with httpx.AsyncClient(timeout=20, transport=transport) as c:
        try:
            r = await c.post(url, params={"language": locale, "format": "detailed"}, headers=headers, content=audio)
        except httpx.TransportError as e:
            raise SpeechError(f"Không kết nối được dịch vụ chấm phát âm: {e}") from e
    if r.status_code == 429:
        raise SpeechError("Hệ thống chấm phát âm đang bận, thử lại sau vài giây", 429)
    if r.status_code >= 400:
        raise SpeechError(f"Dịch vụ chấm phát âm lỗi {r.status_code}")
    return parse_azure(r.json(), locale)


def parse_azure(data: dict, locale: str) -> Assessment:
    if data.get("RecognitionStatus") not in ("Success", None):
        raise SpeechError("Không nghe rõ giọng nói, hãy thử lại ở nơi yên tĩnh hơn", 422)
    best = (data.get("NBest") or [{}])[0]
    pa = best.get("PronunciationAssessment") or best  # API cũ để điểm ngay trên NBest
    words = []
    for w in best.get("Words") or []:
        wpa = w.get("PronunciationAssessment") or w
        words.append(WordScore(w.get("Word", ""), float(wpa.get("AccuracyScore", 0)), wpa.get("ErrorType", "None")))
    a = Assessment(
        provider="azure",
        overall=float(pa.get("PronScore", pa.get("AccuracyScore", 0))),
        accuracy=float(pa.get("AccuracyScore", 0)),
        fluency=float(pa.get("FluencyScore", 0)),
        completeness=float(pa.get("CompletenessScore", 0)),
        recognized=best.get("Display", data.get("DisplayText", "")),
        words=words,
    )
    a.feedback_vi = feedback_vi(a, locale)
    return a


def _mock(audio: bytes, reference: str, locale: str) -> Assessment:
    """Điểm giả lập ổn định theo nội dung audio — chỉ để phát triển giao diện."""
    h = hashlib.sha1(audio).digest()
    tokens = list(reference) if locale.startswith("zh") else reference.split()
    tokens = [t for t in tokens if t.strip() and t not in "，。！？,.!?"] or [reference]
    words = [WordScore(t, 55 + (h[i % len(h)] % 45), "None") for i, t in enumerate(tokens)]
    for w in words:
        if w.accuracy < 60:
            w.error = "Mispronunciation"
    acc = sum(w.accuracy for w in words) / len(words)
    a = Assessment("mock", round(acc * 0.9 + 8, 1), round(acc, 1), 70 + h[0] % 30, 100, reference, words)
    a.feedback_vi = feedback_vi(a, locale)
    return a


def feedback_vi(a: Assessment, locale: str) -> str:
    parts = []
    if a.overall >= 85:
        parts.append("Rất tốt! Phát âm rõ và tự nhiên.")
    elif a.overall >= 70:
        parts.append("Khá tốt, còn vài chỗ cần chỉnh.")
    elif a.overall >= 50:
        parts.append("Tạm được — nghe lại mẫu rồi đọc chậm hơn.")
    else:
        parts.append("Chưa nghe rõ — hãy nghe mẫu vài lần rồi thử lại.")
    weak = [w for w in a.words if w.error == "Mispronunciation" or (w.accuracy < 60 and w.error not in ("Tone", "Omission"))]
    omitted = [w.word for w in a.words if w.error == "Omission"]
    tones = [w.word for w in a.words if w.error == "Tone"]
    if tones:
        parts.append(f"Sai thanh điệu: {'、'.join(tones[:4])} — nghe lại mẫu và chú ý cao độ.")
    if weak:
        names = "、".join(w.word for w in weak[:3]) if locale.startswith("zh") else ", ".join(w.word for w in weak[:3])
        tip = " Chú ý thanh điệu." if locale.startswith("zh") else " Chú ý âm cuối và trọng âm." if locale.startswith("en") else " Chú ý phụ âm căng/bật hơi và patchim."
        parts.append(f"Cần luyện thêm: {names}.{tip}")
    if omitted:
        parts.append(f"Bạn bỏ sót: {', '.join(omitted[:3])}.")
    if a.completeness and a.completeness < 80:
        parts.append("Hãy đọc trọn câu.")
    if a.fluency and a.fluency < 60 and len(a.words) > 3:
        parts.append("Đọc liền mạch hơn, tránh ngắt quãng giữa các từ.")
    return " ".join(parts)


# ---------------- x.ai STT + so khớp với câu mẫu ----------------
_SKIP = set("，。！？、；：,.!?;:'\"“”‘’()（）- ")


def _units(text: str, locale: str) -> list[str]:
    """Đơn vị so khớp: chữ Hán (zh), âm tiết Hangul (ko), từ (en)."""
    if locale.startswith(("zh", "ko")):
        return [c for c in text if c not in _SKIP and not c.isspace()]
    from app.content.grading import normalize

    return [w for w in (normalize(t) for t in text.split()) if w]


def _syllable(ch: str) -> tuple[str, str]:
    from pypinyin import Style, pinyin

    tone = pinyin(ch, style=Style.TONE3, neutral_tone_with_five=True)[0][0]
    return tone.rstrip("12345"), tone[-1:] if tone[-1:].isdigit() else ""


def _pair_block(ref: list[str], hyp: list[str], locale: str) -> list[tuple[str, str | None]]:
    """Ghép chữ mẫu với chữ nghe được trong một đoạn khác nhau. Tiếng Trung: ưu tiên ghép chữ cùng âm (bỏ thanh)
    để phân biệt 'sai thanh' với 'thiếu chữ'; còn lại ghép theo thứ tự, phần dư của câu mẫu là bị bỏ sót."""
    if not locale.startswith("zh"):
        return [(u, hyp[k] if k < len(hyp) else None) for k, u in enumerate(ref)]
    out, j = [], 0
    for k, u in enumerate(ref):
        base = _syllable(u)[0]
        match = next((m for m in range(j, len(hyp)) if _syllable(hyp[m])[0] == base), None)
        left_ref, left_hyp = len(ref) - k, len(hyp) - j
        if match is not None:
            out.append((u, hyp[match]))
            j = match + 1
        elif left_hyp >= left_ref and j < len(hyp):
            out.append((u, hyp[j]))
            j += 1
        else:
            out.append((u, None))
    return out


def compare(reference: str, recognized: str, locale: str) -> list[WordScore]:
    ref, hyp = _units(reference, locale), _units(recognized, locale)
    out: list[WordScore] = []
    sm = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            out += [WordScore(u, 95.0) for u in ref[i1:i2]]
        elif op == "delete":
            out += [WordScore(u, 0.0, "Omission") for u in ref[i1:i2]]
        elif op == "replace":
            heard = hyp[j1:j2]
            pairs = _pair_block(ref[i1:i2], heard, locale)
            for u, got in pairs:
                if got is None:
                    out.append(WordScore(u, 0.0, "Omission"))
                elif locale.startswith("zh") and _syllable(u) == _syllable(got):
                    out.append(WordScore(u, 95.0))  # chữ đồng âm cùng thanh → học viên đọc đúng, STT chọn nhầm chữ
                elif locale.startswith("zh") and _syllable(u)[0] == _syllable(got)[0]:
                    out.append(WordScore(u, 55.0, "Tone"))  # đúng âm, sai thanh
                else:
                    out.append(WordScore(u, 30.0, "Mispronunciation"))
        # "insert": học viên nói thừa — trừ nhẹ ở completeness phía dưới
    return out


async def assess_xai(audio: bytes, reference: str, locale: str, transport: httpx.AsyncBaseTransport | None = None) -> Assessment:
    s = get_settings()
    lang = locale.split("-")[0]
    async with httpx.AsyncClient(base_url=s.xai_base_url, timeout=30, transport=transport, headers={"Authorization": f"Bearer {s.xai_api_key}"}) as c:
        try:
            # Không gửi keyterm = câu mẫu: sẽ làm STT "đoán" theo câu mẫu và che lỗi phát âm.
            r = await c.post("/stt", data={"model": "grok-voice-transcribe-2.0", "language": lang}, files={"file": ("speech.wav", audio, "audio/wav")})
        except httpx.TransportError as e:
            raise SpeechError(f"Không kết nối được x.ai: {e}") from e
    if r.status_code == 429:
        raise SpeechError("Hệ thống chấm phát âm đang bận, thử lại sau vài giây", 429)
    if r.status_code >= 400:
        raise SpeechError(f"x.ai STT lỗi {r.status_code}")
    data = r.json()
    recognized = (data.get("text") or "").strip()
    if not recognized:
        raise SpeechError("Không nghe rõ giọng nói, hãy thử lại ở nơi yên tĩnh hơn", 422)
    words = compare(reference, recognized, locale)
    n = max(1, len(words))
    accuracy = sum(w.accuracy for w in words) / n / 0.95  # khớp hết = 100
    completeness = 100.0 * sum(1 for w in words if w.error != "Omission") / n
    # Độ trôi chảy: phạt khoảng lặng > 0.7 s giữa các từ (dựa trên mốc thời gian của STT)
    ts = data.get("words") or []
    gaps = [b["start"] - a["end"] for a, b in zip(ts, ts[1:]) if "start" in b and "end" in a]
    fluency = max(0.0, 100.0 - 15 * sum(1 for g in gaps if g > 0.7))
    extra = max(0, len(_units(recognized, locale)) - sum(1 for w in words if w.error in ("None", "Tone", "Mispronunciation")))
    overall = max(0.0, min(100.0, 0.7 * min(accuracy, 100) + 0.2 * fluency + 0.1 * completeness - 5 * extra))
    a = Assessment("xai", round(overall, 1), round(min(accuracy, 100), 1), round(fluency, 1), round(completeness, 1), recognized, words)
    a.feedback_vi = feedback_vi(a, locale)
    return a
