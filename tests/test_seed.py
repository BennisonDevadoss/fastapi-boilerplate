import pytest
from pydantic import SecretStr
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config.settings import SETTINGS
from app.repositories import UserRepository
from app.seeders.seed import seed_first_admin

from .conftest import PASSWORD

pytestmark = pytest.mark.anyio


async def test_deleted_first_admin_is_not_recreated(
    session: AsyncSession, monkeypatch
) -> None:
    email = "root@example.com"
    monkeypatch.setattr(SETTINGS, "FIRST_ADMIN_EMAIL", email)
    monkeypatch.setattr(SETTINGS, "FIRST_ADMIN_PASSWORD", SecretStr(PASSWORD))
    user_repo = UserRepository(session)

    await seed_first_admin(session)
    admin = await user_repo.get_by_email(email)
    assert admin is not None
    assert admin.role.name == "admin"

    await user_repo.soft_delete(admin)
    await session.commit()
    await seed_first_admin(session)
    assert await user_repo.get_by_email(email) is None
