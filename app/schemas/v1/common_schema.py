from typing import Annotated, Any, ClassVar

from pydantic import (
    AfterValidator,
    BaseModel,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

# Emails are stored in lowercase, so lookups and uniqueness ignore case.
NormalizedEmail = Annotated[
    EmailStr, Field(max_length=255), AfterValidator(lambda email: email.lower())
]

# Use for every free-text request field. Trimmed, so blank input fails min_length.
# NUL characters are rejected because PostgreSQL cannot store them.
PlainText = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[^\x00]*$")
]

Password = Annotated[str, Field(min_length=8, max_length=128)]


class MessageResponse(BaseModel):
    message: str


class ErrorResponse(BaseModel):
    """Shape of every error response (see ``http_exception_filter``)."""

    errors: list[str]


class PartialUpdateRequest(BaseModel):
    """Base for PATCH bodies: omitted fields are kept.

    Every field is optional, but only those in ``NULLABLE`` may be set to null.
    """

    NULLABLE: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def reject_null(self) -> "PartialUpdateRequest":
        for name in self.model_fields_set - self.NULLABLE:
            if getattr(self, name) is None:
                raise ValueError(f"{name} must not be null")
        return self

    def changes(self) -> dict[str, Any]:
        return self.model_dump(exclude_unset=True)
