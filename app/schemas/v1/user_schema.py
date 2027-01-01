import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel

from app.config.constants import USER_ROLES
from app.config.models import UserBase
from app.lib.pagination import PaginationParams

from .common_schema import NormalizedEmail, PartialUpdateRequest, Password, PlainText


class UserSignupRequest(UserBase):
    """Request schema for self-registration."""

    first_name: PlainText = Field(min_length=1, max_length=75)
    last_name: PlainText | None = Field(default=None, max_length=75)
    email: NormalizedEmail
    mobile_no: PlainText | None = Field(default=None, max_length=20)
    password: Password


class UserCreateRequest(UserSignupRequest):
    """Request schema for creating a user as an admin."""

    role: USER_ROLES = USER_ROLES.MEMBER


class ProfileUpdateRequest(PartialUpdateRequest):
    """Request schema for updating your own profile."""

    NULLABLE = frozenset({"last_name", "mobile_no"})

    first_name: PlainText | None = Field(default=None, min_length=1, max_length=75)
    last_name: PlainText | None = Field(default=None, max_length=75)
    mobile_no: PlainText | None = Field(default=None, max_length=20)


class UserUpdateRequest(ProfileUpdateRequest):
    """Request schema for updating any user as an admin."""

    role: USER_ROLES | None = None
    is_active: bool | None = None


class UserListRequest(PaginationParams):
    """Query parameters for listing users."""

    q: PlainText | None = Field(
        default=None, max_length=100, description="Search by name or email"
    )
    role: USER_ROLES | None = None
    is_active: bool | None = None


class RoleInfo(SQLModel):
    """Role information for user responses."""

    name: str


class UserResponse(UserBase):
    public_id: uuid.UUID
    role: RoleInfo
    is_active: bool
    last_sign_in_at: datetime | None
    created_at: datetime
    updated_at: datetime
