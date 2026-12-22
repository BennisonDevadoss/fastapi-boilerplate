from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement
from sqlmodel import col, func, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config.models import User
from app.utils.datetime_utils import utc_now


class UserRepository:
    """Repository for User database operations. Deleted users are never returned."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, user: User) -> User:
        """Create a new user."""
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def get_by_public_id(self, public_id: UUID) -> User | None:
        """Get user by public ID."""
        result = await self.db.exec(
            select(User)
            .where(User.public_id == public_id)
            .where(col(User.deleted_at).is_(None))
        )
        return result.one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        """Get user by email."""
        result = await self.db.exec(
            select(User)
            .where(User.email == email)
            .where(col(User.deleted_at).is_(None))
        )
        return result.one_or_none()

    async def email_was_ever_used(self, email: str) -> bool:
        """Whether any user has this email, deleted users included."""
        result = await self.db.exec(select(User.id).where(User.email == email).limit(1))
        return result.first() is not None

    async def get_page(
        self, filters: list[ColumnElement[bool]], offset: int, limit: int
    ) -> tuple[list[User], int]:
        """Get one page of users, newest first, and the total number of matches."""
        conditions = [col(User.deleted_at).is_(None), *filters]

        total = await self.db.exec(
            select(func.count()).select_from(User).where(*conditions)
        )
        users = await self.db.exec(
            select(User)
            .where(*conditions)
            # id breaks ties, so pages never overlap
            .order_by(col(User.created_at).desc(), col(User.id).desc())
            .offset(offset)
            .limit(limit)
        )
        return list(users.all()), total.one()

    async def update(self, user: User, values: dict[str, Any]) -> User:
        """Update user fields."""
        user.sqlmodel_update(values)
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def soft_delete(self, user: User) -> None:
        """Soft delete a user."""
        await self.update(user, {"deleted_at": utc_now()})
