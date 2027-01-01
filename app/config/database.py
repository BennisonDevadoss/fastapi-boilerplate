from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel.ext.asyncio.session import AsyncSession

from .settings import SETTINGS

engine = create_async_engine(
    SETTINGS.ASYNC_DATABASE_URL,
    echo=SETTINGS.SHOW_SQL_ALCHEMY_QUERIES,
    # Database errors are logged: keep emails and password hashes out of them
    hide_parameters=True,
    pool_pre_ping=True,  # Verify connections before using
    pool_size=SETTINGS.DATABASE_POOL_SIZE,
    max_overflow=SETTINGS.DATABASE_MAX_OVERFLOW,
)


def new_session() -> AsyncSession:
    """Open a new async session.

    Use it as ``async with new_session() as session:`` outside of request
    handling (Celery tasks, seeders). Inside path operations use ``SessionDep``
    instead.
    """
    return AsyncSession(engine, expire_on_commit=False, autoflush=False)


async def get_session() -> AsyncGenerator[AsyncSession]:
    """FastAPI dependency: one session per request.

    Services own the transaction and commit explicitly. Nothing is committed
    here, because this code resumes after the response has been sent, when a
    failed commit could no longer be reported. Closing the session rolls back
    whatever was left uncommitted.
    """
    async with new_session() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
