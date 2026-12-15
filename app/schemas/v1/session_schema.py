from pydantic import BaseModel, Field

from .common_schema import NormalizedEmail, Password
from .user_schema import UserResponse


class UserSigninRequest(BaseModel):
    email: NormalizedEmail
    password: str = Field(max_length=128)


class UserSigninResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Token lifetime in seconds")
    user: UserResponse


class PasswordChangeRequest(BaseModel):
    old_password: str = Field(max_length=128)
    new_password: Password
