from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints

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
