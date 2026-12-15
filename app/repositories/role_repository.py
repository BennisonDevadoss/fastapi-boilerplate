from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config.models import Role


class RoleRepository:
    """Repository for Role database operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, role: Role) -> Role:
        """Create a new role."""
        self.db.add(role)
        await self.db.flush()
        return role

    async def get_by_name(self, name: str) -> Role | None:
        """Get role by name."""
        result = await self.db.exec(
            select(Role).where(Role.name == name).where(col(Role.deleted_at).is_(None))
        )
        return result.one_or_none()
