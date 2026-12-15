from asyncer import asyncify
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config.logger import logger
from app.config.models import User
from app.exceptions.custom_errors import BadRequestException, UnauthorizedException
from app.repositories import UserRepository
from app.schemas.v1.session_schema import PasswordChangeRequest, UserSigninRequest
from app.utils.datetime_utils import utc_now
from app.utils.password_utils import get_password_hash, verify_password
from app.utils.token_utils import TokenPayload, create_access_token

# Verified when the email is unknown, so that response times don't reveal which
# emails have an account.
DUMMY_PASSWORD_HASH = get_password_hash("dummy-password")


class SessionService:
    """Service layer for authentication and session management."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    async def signin_user(self, params: UserSigninRequest) -> tuple[User, str]:
        user = await self.user_repo.get_by_email(params.email)
        is_valid = await asyncify(verify_password)(
            params.password, user.encrypted_password if user else DUMMY_PASSWORD_HASH
        )

        # Same error for every reason; only the log tells them apart
        if not user or not is_valid or not user.is_active:
            logger.warning(
                "Sign-in failed: "
                + (
                    "unknown email"
                    if not user
                    else f"user {user.id}, "
                    + ("inactive" if is_valid else "invalid password")
                )
            )
            raise UnauthorizedException("Incorrect email or password")

        user = await self.user_repo.update(user, {"last_sign_in_at": utc_now()})
        await self.db.commit()

        access_token = create_access_token(
            TokenPayload(sub=user.public_id, ver=user.token_version)
        )
        logger.info(f"User signed in: {user.id}")
        return user, access_token

    async def signout_user(self, user: User) -> None:
        """Revoke every access token of the user, on all devices."""
        await self.user_repo.update(user, {"token_version": user.token_version + 1})
        await self.db.commit()
        logger.info(f"User signed out: {user.id}")

    async def change_password(
        self, user: User, password_data: PasswordChangeRequest
    ) -> None:
        """Change the password and revoke every access token of the user."""
        if not await asyncify(verify_password)(
            password_data.old_password, user.encrypted_password
        ):
            raise BadRequestException("Current password is incorrect")

        encrypted_password = await asyncify(get_password_hash)(
            password_data.new_password
        )
        await self.user_repo.update(
            user,
            {
                "encrypted_password": encrypted_password,
                "token_version": user.token_version + 1,
            },
        )
        await self.db.commit()
        logger.info(f"Password changed: {user.id}")
