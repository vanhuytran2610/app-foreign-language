from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "dev"  # dev | test | prod
    # Neon/Vercel tự tạo biến có tiền tố do bạn đặt khi kết nối (ví dụ HAVOY_DATABASE_URL), nên nhận cả hai tên.
    database_url: str = Field(
        "postgresql+asyncpg://polyglot:polyglot@localhost:5434/polyglot",
        validation_alias=AliasChoices("DATABASE_URL", "HAVOY_DATABASE_URL"),
    )
    # True khi dùng endpoint pooled (PgBouncer, ví dụ Neon DATABASE_URL): tắt cache prepared statement
    db_pooled: bool = False

    jwt_secret: str = "dev-secret-change-me"
    access_minutes: int = 60
    refresh_days: int = 30
    cookie_secure: bool = False
    admin_username: str = "admin"
    admin_password: str = "admin12345"

    xai_api_key: str = ""
    xai_base_url: str = "https://api.x.ai/v1"
    xai_model: str = "grok-4.20-0309-non-reasoning"
    xai_review_model: str = ""
    xai_tts_voice: str = "eve"

    pron_provider: str = "auto"  # auto | xai | azure | mock
    azure_speech_key: str = ""
    azure_speech_region: str = "southeastasia"

    cron_secret: str = ""
    qstash_token: str = ""
    qstash_url: str = "https://qstash.upstash.io"
    qstash_current_signing_key: str = ""
    qstash_next_signing_key: str = ""
    public_api_url: str = "http://localhost:8010"

    storage_backend: str = "local"  # local | s3
    media_dir: str = ".media"
    s3_endpoint_url: str = ""
    s3_bucket: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_public_base_url: str = ""

    # Cloudinary (lưu avatar). Điền CLOUDINARY_URL=cloudinary://<key>:<secret>@<cloud> hoặc 3 biến riêng.
    cloudinary_url: str = ""
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""
    cloudinary_folder: str = "havoy/avatars"
    max_avatar_bytes: int = 3_000_000

    cors_origins: str = "http://localhost:5173,http://localhost:5174"
    timezone: str = "Asia/Ho_Chi_Minh"
    pron_daily_limit: int = 200
    feedback_daily_limit: int = 10
    explain_daily_limit: int = 30
    max_audio_bytes: int = 2_000_000

    @property
    def use_pooler(self) -> bool:
        """Endpoint pooled của Neon có "-pooler" trong host: tự bật chế độ PgBouncer."""
        return self.db_pooled or "-pooler" in urlsplit(self.database_url).netloc

    @property
    def is_prod(self) -> bool:
        return self.env == "prod"

    @property
    def review_model(self) -> str:
        return self.xai_review_model or self.xai_model

    def async_db_url(self) -> tuple[str, dict]:
        """Chuẩn hóa DATABASE_URL (kể cả dạng postgres:// của Neon) cho asyncpg.

        asyncpg không hiểu `sslmode`/`channel_binding` trên URL nên chuyển sang connect_args.
        """
        parts = urlsplit(self.database_url)
        scheme = "postgresql+asyncpg"
        query = dict(parse_qsl(parts.query))
        connect_args: dict = {}
        sslmode = query.pop("sslmode", None)
        query.pop("channel_binding", None)
        if sslmode and sslmode != "disable":
            connect_args["ssl"] = "require"
        url = urlunsplit((scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))
        return url, connect_args


@lru_cache
def get_settings() -> Settings:
    return Settings()
