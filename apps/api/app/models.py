from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def ts(nullable: bool = False):
    return mapped_column(DateTime(timezone=True), server_default=None if nullable else func.now(), nullable=nullable)


# ---------------- Danh mục nội dung ----------------
class Language(Base):
    __tablename__ = "languages"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)
    name: Mapped[str] = mapped_column(String(60))  # tên tiếng Việt: "Tiếng Trung"
    native_name: Mapped[str] = mapped_column(String(60))
    reading_system: Mapped[str] = mapped_column(String(20), default="none")  # none | pinyin | romaja
    tts_lang: Mapped[str] = mapped_column(String(10))  # mã ngôn ngữ của x.ai TTS: en | zh | ko
    azure_locale: Mapped[str] = mapped_column(String(10))  # en-US | zh-CN | ko-KR
    speech_lang: Mapped[str] = mapped_column(String(10))  # mã BCP-47 cho speechSynthesis trên trình duyệt
    color: Mapped[str] = mapped_column(String(10), default="#2b59ff")
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Domain(Base):
    __tablename__ = "domains"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(60))
    position: Mapped[int] = mapped_column(Integer, default=0)


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (UniqueConstraint("language_id", "domain_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    language_id: Mapped[int] = mapped_column(ForeignKey("languages.id"))
    domain_id: Mapped[int] = mapped_column(ForeignKey("domains.id"))
    slug: Mapped[str] = mapped_column(String(40), unique=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="published")  # draft | published
    created_at: Mapped[datetime] = ts()
    language: Mapped[Language] = relationship(lazy="joined")
    domain: Mapped[Domain] = relationship(lazy="joined")
    levels: Mapped[list["Level"]] = relationship(back_populates="course", order_by="Level.position")


class Level(Base):
    __tablename__ = "levels"
    __table_args__ = (UniqueConstraint("course_id", "position"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(60))
    goal: Mapped[str] = mapped_column(Text, default="")
    course: Mapped[Course] = relationship(back_populates="levels")
    lessons: Mapped[list["Lesson"]] = relationship(back_populates="level", order_by="Lesson.position")


class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (UniqueConstraint("level_id", "position"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    level_id: Mapped[int] = mapped_column(ForeignKey("levels.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(160))
    objectives_vi: Mapped[str] = mapped_column(Text, default="")
    est_minutes: Mapped[int] = mapped_column(Integer, default=10)
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | review | published
    version: Mapped[int] = mapped_column(Integer, default=1)
    content: Mapped[dict] = mapped_column(JSONB, default=lambda: {"steps": []})
    created_by_ai: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    published_at: Mapped[datetime | None] = ts(nullable=True)
    level: Mapped[Level] = relationship(back_populates="lessons")


class LessonResource(Base):
    __tablename__ = "lesson_resources"
    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10))  # article | video | link
    url: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text, default="")
    source_domain: Mapped[str] = mapped_column(String(120), default="")
    video_id: Mapped[str | None] = mapped_column(String(20))
    start_s: Mapped[int | None] = mapped_column(Integer)
    end_s: Mapped[int | None] = mapped_column(Integer)
    summary_vi: Mapped[str] = mapped_column(Text, default="")
    excerpt: Mapped[str] = mapped_column(Text, default="")  # trích đoạn ngắn, không lưu toàn văn
    vocab_hits: Mapped[list] = mapped_column(JSONB, default=list)
    coverage: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="candidate")  # candidate | approved | rejected | hidden
    link_status: Mapped[str] = mapped_column(String(30), default="unchecked")  # ok | broken | not_embeddable | unchecked
    last_checked_at: Mapped[datetime | None] = ts(nullable=True)
    created_at: Mapped[datetime] = ts()
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))


class SourceAllowlist(Base):
    __tablename__ = "source_allowlist"
    id: Mapped[int] = mapped_column(primary_key=True)
    domain: Mapped[str] = mapped_column(String(120), unique=True)
    lang: Mapped[str] = mapped_column(String(10), default="")
    note: Mapped[str] = mapped_column(Text, default="")


class LevelWord(Base):
    """Danh sách từ theo cấp (HSK, CEFR, TOPIK...) do admin nhập, dùng để kiểm tra từ đúng cấp."""

    __tablename__ = "level_wordlists"
    __table_args__ = (UniqueConstraint("lang", "word"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    lang: Mapped[str] = mapped_column(String(10), index=True)
    word: Mapped[str] = mapped_column(String(80))
    level: Mapped[int] = mapped_column(Integer)  # 1..5 theo cấp của khóa học
    source: Mapped[str] = mapped_column(String(40), default="")


# ---------------- Người dùng & học tập ----------------
class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)  # luôn lưu chữ thường
    email: Mapped[str | None] = mapped_column(String(200), unique=True)  # không còn dùng để đăng nhập, giữ dữ liệu cũ
    password_hash: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(100))
    avatar_url: Mapped[str | None] = mapped_column(String(500))  # ảnh trên Cloudinary (có version → tự phá cache)
    role: Mapped[str] = mapped_column(String(20), default="user")  # user | admin
    daily_goal_min: Mapped[int] = mapped_column(Integer, default=15)
    token_version: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = ts()
    last_active_at: Mapped[datetime | None] = ts(nullable=True)


class RefreshToken(Base):
    """Mỗi refresh token đã cấp. Xoay vòng: mỗi lần refresh thu hồi token cũ, cấp token mới cùng `family`.
    Dùng lại token đã thu hồi = dấu hiệu bị đánh cắp → thu hồi cả family."""

    __tablename__ = "refresh_tokens"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    jti: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    family: Mapped[str] = mapped_column(String(64), index=True)
    client: Mapped[str] = mapped_column(String(10))  # web | admin
    user_agent: Mapped[str] = mapped_column(String(300), default="")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = ts(nullable=True)
    replaced_by: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = ts()


class Enrollment(Base):
    __tablename__ = "enrollments"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True)
    current_lesson_id: Mapped[int | None] = mapped_column(ForeignKey("lessons.id", ondelete="SET NULL"))
    started_at: Mapped[datetime] = ts()
    last_seen_at: Mapped[datetime] = ts()


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True)
    status: Mapped[str] = mapped_column(String(20), default="in_progress")  # in_progress | completed
    best_score: Mapped[float] = mapped_column(Float, default=0)
    completed_at: Mapped[datetime | None] = ts(nullable=True)
    updated_at: Mapped[datetime] = ts()


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (
        Index("ix_attempts_user_created", "user_id", "created_at"),
        Index("ix_attempts_lesson_step", "lesson_id", "step_id"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"))
    step_id: Mapped[str] = mapped_column(String(40))
    type: Mapped[str] = mapped_column(String(30))
    skill: Mapped[str] = mapped_column(String(20))
    answer: Mapped[dict | list | str | int | None] = mapped_column(JSONB)
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    score: Mapped[float | None] = mapped_column(Float)  # 0..1
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = ts()


class SpeechAttempt(Base):
    __tablename__ = "speech_attempts"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"))
    step_id: Mapped[str] = mapped_column(String(40))
    provider: Mapped[str] = mapped_column(String(20))  # azure | mock
    reference_text: Mapped[str] = mapped_column(Text)
    overall: Mapped[float] = mapped_column(Float)
    accuracy: Mapped[float] = mapped_column(Float)
    fluency: Mapped[float] = mapped_column(Float)
    completeness: Mapped[float] = mapped_column(Float)
    detail: Mapped[dict] = mapped_column(JSONB, default=dict)
    feedback_vi: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = ts()


class UserDailyStats(Base):
    """Cộng dồn mỗi lượt làm bài (upsert O(1)); trang tiến độ chỉ đọc vài chục dòng."""

    __tablename__ = "user_daily_stats"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    skill: Mapped[str] = mapped_column(String(20), primary_key=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    correct: Mapped[int] = mapped_column(Integer, default=0)
    graded: Mapped[int] = mapped_column(Integer, default=0)
    score_sum: Mapped[float] = mapped_column(Float, default=0)
    seconds: Mapped[int] = mapped_column(Integer, default=0)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    new_items: Mapped[int] = mapped_column(Integer, default=0)


Index("ix_uds_day", UserDailyStats.day)


# ---------------- Góp ý, kiểm duyệt, AI ----------------
class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (Index("ix_feedback_status_created", "status", "created_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(20))  # content_error | feature | bug | other
    rating: Mapped[int | None] = mapped_column(Integer)
    message: Mapped[str] = mapped_column(Text)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"))
    lesson_id: Mapped[int | None] = mapped_column(ForeignKey("lessons.id", ondelete="SET NULL"), index=True)
    step_id: Mapped[str | None] = mapped_column(String(40))
    page: Mapped[str] = mapped_column(String(200), default="")
    user_agent: Mapped[str] = mapped_column(String(300), default="")
    status: Mapped[str] = mapped_column(String(20), default="new")  # new | in_progress | resolved | wont_fix
    reply: Mapped[str] = mapped_column(Text, default="")
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # admin đã đọc (None = chưa đọc)
    created_at: Mapped[datetime] = ts()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ContentFlag(Base):
    __tablename__ = "content_flags"
    __table_args__ = (Index("ix_flags_status_created", "status", "created_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int | None] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    resource_id: Mapped[int | None] = mapped_column(ForeignKey("lesson_resources.id", ondelete="CASCADE"))
    step_id: Mapped[str | None] = mapped_column(String(40))
    source: Mapped[str] = mapped_column(String(20))  # validator | ai_review | user_report | stats | link_check
    rule: Mapped[str] = mapped_column(String(60))
    severity: Mapped[str] = mapped_column(String(10))  # info | warn | error
    message: Mapped[str] = mapped_column(Text, default="")
    detail: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open | fixed | dismissed
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = ts()
    resolved_at: Mapped[datetime | None] = ts(nullable=True)


class AiJob(Base):
    __tablename__ = "ai_jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(30))  # generate_level
    params: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="queued")  # queued | running | done | failed
    stage: Mapped[str] = mapped_column(String(40), default="")
    total: Mapped[int] = mapped_column(Integer, default=0)
    done: Mapped[int] = mapped_column(Integer, default=0)
    failed: Mapped[int] = mapped_column(Integer, default=0)
    flag_count: Mapped[int] = mapped_column(Integer, default=0)
    result: Mapped[dict] = mapped_column(JSONB, default=dict)
    error: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = ts()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AiUsage(Base):
    __tablename__ = "ai_usage"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    provider: Mapped[str] = mapped_column(String(20))
    feature: Mapped[str] = mapped_column(String(40))
    units: Mapped[float] = mapped_column(Float, default=0)  # token, ký tự, giây audio
    unit: Mapped[str] = mapped_column(String(20), default="")
    created_at: Mapped[datetime] = ts()


class MediaAsset(Base):
    __tablename__ = "media_assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(80), unique=True)  # sha1(lang|voice|text)
    lang: Mapped[str] = mapped_column(String(10))
    voice: Mapped[str] = mapped_column(String(30))
    text: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = ts()
