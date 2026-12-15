from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError

from app.config.constants import USER_ROLES
from app.config.database import SessionDep
from app.config.logger import user_id_context
from app.config.models import User
from app.exceptions.custom_errors import ForbiddenException, UnauthorizedException
from app.repositories import UserRepository
from app.utils.token_utils import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
) -> User:
    """Get current authenticated user from the JWT bearer token."""
    if not credentials:
        raise UnauthorizedException("You need to sign in to access this resource")

    try:
        payload = decode_access_token(credentials.credentials)
    except (InvalidTokenError, ValidationError) as e:
        raise UnauthorizedException("Session has expired") from e

    user = await UserRepository(session).get_by_public_id(payload.sub)
    if not user or not user.is_active or user.token_version != payload.ver:
        raise UnauthorizedException("Session has expired")

    # Set logger context for the remainder of this request
    user_id_context.set(user.id)

    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def require_roles(*allowed_roles: USER_ROLES) -> Callable[..., Awaitable[User]]:
    """Build a dependency that only lets users with one of ``allowed_roles`` in."""

    async def role_checker(user: CurrentUserDep) -> User:
        if user.role.name not in allowed_roles:
            raise ForbiddenException(
                "You do not have the necessary permissions to access this resource"
            )
        return user

    return role_checker


# Reusable role-guarded user dependencies
AdminDep = Annotated[User, Depends(require_roles(USER_ROLES.ADMIN))]
