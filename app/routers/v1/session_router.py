from fastapi import APIRouter, status

from app.config.constants import USER_ROLES
from app.config.models import User
from app.config.settings import SETTINGS
from app.dependencies.auth import CurrentUserDep
from app.dependencies.services import SessionServiceDep, UserServiceDep
from app.schemas.v1.common_schema import MessageResponse
from app.schemas.v1.session_schema import (
    PasswordChangeRequest,
    UserSigninRequest,
    UserSigninResponse,
)
from app.schemas.v1.user_schema import UserResponse, UserSignupRequest

session_router = APIRouter(prefix="/auth", tags=["Session"])


@session_router.post(
    "/signup",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="User sign-up",
)
async def signup_user(user_data: UserSignupRequest, service: UserServiceDep) -> User:
    return await service.create_user(user_data, role=USER_ROLES.MEMBER)


@session_router.post("/signin", summary="User sign-in")
async def signin_user(
    params: UserSigninRequest, service: SessionServiceDep
) -> UserSigninResponse:
    user, access_token = await service.signin_user(params)
    return UserSigninResponse(
        access_token=access_token,
        expires_in=SETTINGS.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )


@session_router.post("/signout", summary="Sign out on all devices")
async def signout_user(
    current_user: CurrentUserDep, service: SessionServiceDep
) -> MessageResponse:
    await service.signout_user(current_user)
    return MessageResponse(message="Successfully signed out")


@session_router.put(
    "/password",
    summary="Change password",
    description="Change your password and sign out on all devices",
)
async def change_password(
    password_data: PasswordChangeRequest,
    current_user: CurrentUserDep,
    service: SessionServiceDep,
) -> MessageResponse:
    await service.change_password(current_user, password_data)
    return MessageResponse(message="Password changed successfully")
