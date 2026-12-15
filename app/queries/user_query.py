from sqlalchemy import ColumnElement
from sqlmodel import col, or_

from app.config.models import Role, User
from app.schemas.v1.user_schema import UserListRequest


def build_user_filters(params: UserListRequest) -> list[ColumnElement[bool]]:
    """Build the filter conditions for listing users."""
    filters: list[ColumnElement[bool]] = []

    # Global search ('q')
    if params.q:
        filters.append(
            or_(
                col(User.first_name).icontains(params.q, autoescape=True),
                col(User.last_name).icontains(params.q, autoescape=True),
                col(User.email).icontains(params.q, autoescape=True),
            )
        )

    # Column filters
    if params.role:
        filters.append(col(User.role).has(col(Role.name) == params.role))

    if params.is_active is not None:
        filters.append(col(User.is_active).is_(params.is_active))

    return filters
