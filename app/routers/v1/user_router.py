from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.config.models import User
from app.dependencies.auth import AdminDep, CurrentUserDep
from app.dependencies.services import UserServiceDep
from app.lib.pagination import PaginatedResponse, build_pagination
from app.schemas.v1.user_schema import (
    ProfileUpdateRequest,
    UserCreateRequest,
    UserListRequest,
    UserResponse,
    UserUpdateRequest,
)

user_router = APIRouter(prefix="/users", tags=["Users"])


# NOTE: "/me" must stay above "/{public_id}"
@user_router.get("/me", response_model=UserResponse, summary="Get your profile")
async def get_profile(current_user: CurrentUserDep) -> User:
    return current_user


@user_router.patch("/me", response_model=UserResponse, summary="Update your profile")
async def update_profile(
    update_data: ProfileUpdateRequest,
    current_user: CurrentUserDep,
    service: UserServiceDep,
) -> User:
    return await service.update_profile(current_user, update_data)


@user_router.get("", summary="List users (admin only)")
async def list_users(
    params: Annotated[UserListRequest, Query()],
    _: AdminDep,
    service: UserServiceDep,
) -> PaginatedResponse[UserResponse]:
    users, total = await service.list_users(params)
    return PaginatedResponse(
        items=[UserResponse.model_validate(user) for user in users],
        pagination=build_pagination(total, params),
    )


@user_router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create user (admin only)",
)
async def create_user(
    user_data: UserCreateRequest, _: AdminDep, service: UserServiceDep
) -> User:
    return await service.create_user(user_data, role=user_data.role)


@user_router.get(
    "/{public_id}", response_model=UserResponse, summary="Get user (admin only)"
)
async def get_user(public_id: UUID, _: AdminDep, service: UserServiceDep) -> User:
    return await service.get_user(public_id)


@user_router.patch(
    "/{public_id}", response_model=UserResponse, summary="Update user (admin only)"
)
async def update_user(
    public_id: UUID,
    update_data: UserUpdateRequest,
    current_user: AdminDep,
    service: UserServiceDep,
) -> User:
    return await service.update_user(public_id, update_data, current_user)


@user_router.delete(
    "/{public_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft delete user (admin only)",
)
async def delete_user(
    public_id: UUID, current_user: AdminDep, service: UserServiceDep
) -> None:
    await service.delete_user(public_id, current_user)
