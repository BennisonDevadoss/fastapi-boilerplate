import uuid
from datetime import timedelta

import jwt
from pydantic import BaseModel

from app.config.settings import SETTINGS
from app.utils.datetime_utils import utc_now


class TokenPayload(BaseModel):
    sub: uuid.UUID  # User.public_id
    ver: int  # User.token_version


def create_access_token(payload: TokenPayload) -> str:
    """Create a signed access token that expires."""
    now = utc_now()
    claims = payload.model_dump(mode="json") | {
        "iat": now,
        "exp": now + timedelta(minutes=SETTINGS.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(
        claims,
        SETTINGS.JWT_SECRET_KEY.get_secret_value(),
        algorithm=SETTINGS.ALGORITHM,
    )


def decode_access_token(token: str) -> TokenPayload:
    """Verify a token and return its payload.

    Raises ``jwt.InvalidTokenError`` or ``pydantic.ValidationError`` if invalid.
    """
    claims = jwt.decode(
        token,
        SETTINGS.JWT_SECRET_KEY.get_secret_value(),
        algorithms=[SETTINGS.ALGORITHM],
        options={"require": ["exp", "sub"]},
    )
    return TokenPayload.model_validate(claims)
