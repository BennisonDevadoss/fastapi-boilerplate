"""Idempotent seed data: safe to run on every deployment."""

import asyncio

from sqlmodel.ext.asyncio.session import AsyncSession

from app.config.constants import USER_ROLES
from app.config.database import engine, new_session
from app.config.logger import logger
from app.config.models import Role
from app.config.settings import SETTINGS
from app.repositories import RoleRepository, UserRepository
from app.schemas.v1.user_schema import UserCreateRequest
from app.seeders.role_data import ROLES
from app.services import UserService


async def seed_roles(db: AsyncSession) -> None:
    role_repo = RoleRepository(db)
    for name in ROLES:
        if not await role_repo.get_by_name(name):
            await role_repo.create(Role(name=name))
            logger.info(f"Role created: {name}")
    await db.commit()


async def seed_first_admin(db: AsyncSession) -> None:
    """Create the first admin from the settings, once.

    Never changes an existing user, nor brings back an admin who was deleted.
    """
    if not SETTINGS.FIRST_ADMIN_EMAIL or not SETTINGS.FIRST_ADMIN_PASSWORD:
        logger.info("FIRST_ADMIN_EMAIL/FIRST_ADMIN_PASSWORD not set, no admin created")
        return

    admin = UserCreateRequest(
        first_name="Admin",
        email=SETTINGS.FIRST_ADMIN_EMAIL,
        password=SETTINGS.FIRST_ADMIN_PASSWORD.get_secret_value(),
    )
    if not await UserRepository(db).email_was_ever_used(admin.email):
        await UserService(db).create_user(admin, role=USER_ROLES.ADMIN)


async def seed() -> None:
    async with new_session() as db:
        await seed_roles(db)
        await seed_first_admin(db)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
