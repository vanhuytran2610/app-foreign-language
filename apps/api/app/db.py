from collections.abc import AsyncIterator
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import get_settings

_engine = None
_maker: async_sessionmaker[AsyncSession] | None = None


def get_engine():
    global _engine, _maker
    if _engine is None:
        s = get_settings()
        url, connect_args = s.async_db_url()
        kwargs: dict = {"pool_pre_ping": True}
        if s.use_pooler:
            # PgBouncer (transaction mode) không giữ prepared statement giữa các transaction
            connect_args |= {
                "statement_cache_size": 0,
                "prepared_statement_cache_size": 0,
                "prepared_statement_name_func": lambda: f"__asyncpg_{uuid4()}__",
            }
        if s.is_prod:
            # Serverless: pool phía app nhỏ, PgBouncer của Neon lo phần gom kết nối
            kwargs |= {"pool_size": 2, "max_overflow": 2, "pool_recycle": 300}
        if s.env == "test":
            kwargs = {"poolclass": NullPool}
        _engine = create_async_engine(url, connect_args=connect_args, **kwargs)
        _maker = async_sessionmaker(_engine, expire_on_commit=False)
    return _engine


def session_maker() -> async_sessionmaker[AsyncSession]:
    get_engine()
    assert _maker is not None
    return _maker


async def get_session() -> AsyncIterator[AsyncSession]:
    async with session_maker()() as session:
        yield session
