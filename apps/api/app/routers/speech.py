from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from sqlalchemy import select

from app.ai import prompts
from app.ai.xai import AIUnavailable, get_ai
from app.config import get_settings
from app.content.schemas import find_step
from app.models import AiUsage, Attempt, SpeechAttempt
from app.routers.common import load_lesson
from app.security import SessionDep, UserDep
from app.services import speech, stats
from app.services.quota import day_start_utc, enforce_daily

router = APIRouter(prefix="/speech", tags=["speech"])


@router.post("/assess")
async def assess(user: UserDep, db: SessionDep, lesson_id: int = Form(), step_id: str = Form(max_length=40), duration_ms: int = Form(0), audio: UploadFile = File()):
    s = get_settings()
    data = await audio.read(s.max_audio_bytes + 1)
    if len(data) > s.max_audio_bytes:
        raise HTTPException(413, "File ghi âm quá lớn")
    lesson, _, course = await load_lesson(db, lesson_id, user)
    step = find_step(lesson.content, step_id)
    if not step or step["type"] not in ("pron_word", "pron_sentence"):
        raise HTTPException(400, "Bước này không phải bài phát âm")
    await enforce_daily(db, SpeechAttempt, user.id, s.pron_daily_limit, "chấm phát âm")
    locale = course.language.azure_locale
    try:
        a = await speech.assess(data, step["text"], locale)  # câu mẫu lấy từ DB, không tin client
    except speech.SpeechError as e:
        raise HTTPException(e.status, str(e)) from e
    words = [{"word": w.word, "accuracy": round(w.accuracy), "error": w.error} for w in a.words]
    sa = SpeechAttempt(
        user_id=user.id, lesson_id=lesson.id, step_id=step_id, provider=a.provider, reference_text=step["text"],
        overall=a.overall, accuracy=a.accuracy, fluency=a.fluency, completeness=a.completeness,
        detail={"words": words, "recognized": a.recognized}, feedback_vi=a.feedback_vi,
    )
    db.add(sa)
    score = round(a.overall / 100, 3)
    db.add(Attempt(user_id=user.id, lesson_id=lesson.id, step_id=step_id, type=step["type"], skill="pronunciation",
                   answer={"speech": True}, is_correct=a.overall >= 70, score=score, duration_ms=duration_ms))
    await stats.bump(db, user.id, "pronunciation", is_correct=a.overall >= 70, score=score, seconds=duration_ms // 1000)
    if a.provider in ("azure", "xai"):
        db.add(AiUsage(user_id=user.id, provider=a.provider, feature="pronunciation", units=round(speech.wav_seconds(data), 2), unit="seconds"))
    await db.commit()
    return {
        "id": sa.id, "provider": a.provider, "overall": round(a.overall), "accuracy": round(a.accuracy), "fluency": round(a.fluency),
        "completeness": round(a.completeness), "recognized": a.recognized, "words": words, "feedback_vi": a.feedback_vi,
        "passed": a.overall >= 70,
    }


@router.post("/{attempt_id}/explain")
async def explain(attempt_id: int, user: UserDep, db: SessionDep):
    sa = await db.get(SpeechAttempt, attempt_id)
    if not sa or sa.user_id != user.id:
        raise HTTPException(404, "Không tìm thấy lượt chấm")
    if sa.detail.get("explain"):
        return {"text": sa.detail["explain"]}
    used = (await db.execute(
        select(AiUsage.id).where(AiUsage.user_id == user.id, AiUsage.feature == "explain", AiUsage.created_at >= day_start_utc())
    )).all()
    if len(used) >= get_settings().explain_daily_limit:
        raise HTTPException(429, "Bạn đã dùng hết lượt giải thích hôm nay")
    lesson, _, course = await load_lesson(db, sa.lesson_id, user)
    try:
        text, tokens = await get_ai().chat_text(
            "Bạn là giáo viên phát âm cho người Việt. Trả lời ngắn gọn bằng tiếng Việt.",
            prompts.explain_prompt(course.language.name, sa.reference_text, sa.detail.get("words", [])),
        )
    except AIUnavailable as e:
        raise HTTPException(503, "Tính năng giải thích bằng AI chưa sẵn sàng") from e
    sa.detail = {**sa.detail, "explain": text}
    db.add(AiUsage(user_id=user.id, provider="xai", feature="explain", units=tokens, unit="tokens"))
    await db.commit()
    return {"text": text}
