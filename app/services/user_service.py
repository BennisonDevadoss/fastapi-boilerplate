from uuid import UUID

from asyncer import asyncify
from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config.constants import USER_ROLES
from app.config.logger import logger
from app.config.models import Role, User
from app.exceptions.custom_errors import (
    BadRequestException,
    ConflictException,
    NotFoundException,
)
from app.queries.user_query import build_user_filters
from app.repositories import RoleRepository, UserRepository
from app.schemas.v1.user_schema import (
    ProfileUpdateRequest,
    UserListRequest,
    UserSignupRequest,
    UserUpdateRequest,
)
from app.utils.password_utils import get_password_hash


class UserService:
    """Service layer for user management business logic."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.role_repo = RoleRepository(db)

    async def list_users(self, params: UserListRequest) -> tuple[list[User], int]:
        return await self.user_repo.get_page(
            build_user_filters(params), offset=params.offset, limit=params.per_page
        )

    async def get_user(self, public_id: UUID) -> User:
        user = await self.user_repo.get_by_public_id(public_id)
        if not user:
            raise NotFoundException("User not found")
        return user

    async def create_user(self, user_data: UserSignupRequest, role: USER_ROLES) -> User:
        if await self.user_repo.get_by_email(user_data.email):
            raise ConflictException("Email already exists")

        db_role = await self._get_role(role)
        encrypted_password = await asyncify(get_password_hash)(user_data.password)
        user = User.model_validate(
            user_data.model_dump(exclude={"password", "role"}),
            update={
                "role_id": db_role.id,
                "encrypted_password": encrypted_password,
            },
        )
        try:
            created = await self.user_repo.create(user)
        except IntegrityError as e:
            # A concurrent request took the email after the check above
            await self.db.rollback()
            raise ConflictException("Email already exists") from e
        await self.db.commit()

        logger.info(f"User created: {created.id} ({role})")
        return created

    async def update_profile(
        self, user: User, update_data: ProfileUpdateRequest
    ) -> User:
        updated = await self.user_repo.update(
            user, update_data.model_dump(exclude_unset=True)
        )
        await self.db.commit()
        return updated

    async def update_user(
        self, public_id: UUID, update_data: UserUpdateRequest, current_user: User
    ) -> User:
        user = await self.get_user(public_id)
        values = update_data.model_dump(exclude_unset=True)

        # Admins must not lock themselves out
        if user.id == current_user.id and values.keys() & {"role", "is_active"}:
            raise BadRequestException("You cannot change your own role or status")

        if "role" in values:
            values["role_id"] = (await self._get_role(values.pop("role"))).id

        updated = await self.user_repo.update(user, values)
        await self.db.commit()

        logger.info(f"User updated: {updated.id}")
        return updated

    async def delete_user(self, public_id: UUID, current_user: User) -> None:
        user = await self.get_user(public_id)
        if user.id == current_user.id:
            raise BadRequestException("You cannot delete your own account")

        await self.user_repo.soft_delete(user)
        await self.db.commit()
        logger.info(f"User deleted: {user.id}")

    async def _get_role(self, name: USER_ROLES) -> Role:
        role = await self.role_repo.get_by_name(name)
        if not role:
            raise RuntimeError(f"Role '{name}' is missing, run `make seed`")
        return role
