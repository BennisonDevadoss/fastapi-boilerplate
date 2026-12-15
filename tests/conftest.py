"""Test setup.

Tests run on a real PostgreSQL database, created if missing and migrated with
Alembic. Each test runs in a transaction that is rolled back at the end.
"""

import asyncio
import os
from collections.abc import AsyncGenerator
from pathlib import Path

# Must be set before anything from `app` is imported
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/app_test"
)
os.environ["JWT_SECRET_KEY"] = "test-secret-key-that-is-long-enough"

import asyncpg
import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config.constants import USER_ROLES
from app.config.database import get_session
from app.config.models import User
from app.config.settings import SETTINGS
from app.main import app
from app.schemas.v1.user_schema import UserSignupRequest
from app.seeders.seed import seed_roles
from app.services import UserService
from app.utils.token_utils import TokenPayload, create_access_token

PASSWORD = "Test@1234"


async def create_database_if_missing() -> None:
    url = make_url(SETTINGS.ASYNC_DATABASE_URL)
    if not (url.database or "").endswith("_test"):
        pytest.exit("The test database name must end with '_test'", returncode=1)

    server_url = url.set(drivername="postgresql", database="postgres")
    connection = await asyncpg.connect(server_url.render_as_string(hide_password=False))
    try:
        await connection.execute(f'CREATE DATABASE "{url.database}"')
    except asyncpg.DuplicateDatabaseError:
        pass
    finally:
        await connection.close()


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(Path(__file__).parents[1] / "alembic.ini")


@pytest.fixture(scope="session")
def database(alembic_config: Config) -> None:
    asyncio.run(create_database_if_missing())
    command.upgrade(alembic_config, "head")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def session(database: None, anyio_backend: str) -> AsyncGenerator[AsyncSession]:
    engine = create_async_engine(SETTINGS.ASYNC_DATABASE_URL, poolclass=NullPool)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        # commit() inside the app only releases a savepoint
        async with AsyncSession(
            connection,
            expire_on_commit=False,
            autoflush=False,
            join_transaction_mode="create_savepoint",
        ) as session:
            await seed_roles(session)
            yield session
        await transaction.rollback()
    await engine.dispose()


@pytest.fixture
async def client(session: AsyncSession) -> AsyncGenerator[AsyncClient]:
    app.dependency_overrides[get_session] = lambda: session
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
    app.dependency_overrides.clear()


async def create_user(session: AsyncSession, email: str, role: USER_ROLES) -> User:
    return await UserService(session).create_user(
        UserSignupRequest(first_name="Test", email=email, password=PASSWORD), role=role
    )


def auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(
        TokenPayload(sub=user.public_id, ver=user.token_version)
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def admin(session: AsyncSession) -> User:
    return await create_user(session, "admin@example.com", USER_ROLES.ADMIN)


@pytest.fixture
async def member(session: AsyncSession) -> User:
    return await create_user(session, "member@example.com", USER_ROLES.MEMBER)
