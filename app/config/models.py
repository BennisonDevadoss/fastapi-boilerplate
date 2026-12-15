"""SQLModel table models.

All table models live in this module so relationship annotations resolve
without circular imports and so ``SQLModel.metadata`` is complete as soon as
this module is imported (Alembic relies on that).

Split model pattern: ``<Entity>Base`` holds the columns shared with the API,
``<Entity>(<Entity>Base, table=True)`` adds table-only columns and
relationships, and the request/response models in ``app.schemas`` inherit from
the same base. Keep input-only validation (``min_length``, ``ge``...) on the
request models, so reading existing rows never fails validation.

Datetime columns are plain ``datetime`` -> SQLModel ``UTCDateTime``
(``timestamptz``): write timezone-aware values (``app.utils.datetime_utils``),
read back aware UTC datetimes.
"""

import uuid
from datetime import datetime

from sqlmodel import Field, Index, Relationship, SQLModel, Text, func, text

from app.utils.datetime_utils import utc_now

# Deterministic constraint names, so migrations can always drop or alter them.
# Must be set before any table model is defined.
SQLModel.metadata.naming_convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class AuditableMixin(SQLModel):
    """Adds created_at, updated_at, and deleted_at columns to table models."""

    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column_kwargs={"server_default": func.now()},
    )
    updated_at: datetime = Field(
        default_factory=utc_now,
        # Bumped on every ORM UPDATE. Computed in Python so the new value is
        # already loaded afterwards (no lazy-load in async code).
        sa_column_kwargs={"server_default": func.now(), "onupdate": utc_now},
    )
    deleted_at: datetime | None = None


class Role(AuditableMixin, table=True):
    __tablename__ = "roles"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=50, unique=True)

    # Relationships
    users: list["User"] = Relationship(back_populates="role")


class UserBase(SQLModel):
    """User profile columns shared by the table model and its API schemas."""

    first_name: str = Field(max_length=75)
    last_name: str | None = Field(default=None, max_length=75)
    email: str = Field(max_length=255)
    mobile_no: str | None = Field(default=None, max_length=20)


class User(UserBase, AuditableMixin, table=True):
    __tablename__ = "users"

    # Partial index: emails are unique only among non-deleted users
    __table_args__ = (
        Index(
            "ix_users_email_active",
            "email",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    # The only identifier exposed through the API
    public_id: uuid.UUID = Field(default_factory=uuid.uuid4, unique=True)

    # Foreign keys
    role_id: int = Field(foreign_key="roles.id", index=True)

    is_active: bool = Field(
        default=True, sa_column_kwargs={"server_default": text("true")}
    )
    encrypted_password: str = Field(sa_type=Text)
    # Embedded in access tokens. Incrementing it revokes every issued token.
    token_version: int = Field(
        default=0, sa_column_kwargs={"server_default": text("0")}
    )
    last_sign_in_at: datetime | None = None

    # Relationships. Async code cannot lazy-load, and the role is needed on
    # every authenticated request, so it is always loaded with the user.
    role: Role = Relationship(
        back_populates="users", sa_relationship_kwargs={"lazy": "selectin"}
    )
