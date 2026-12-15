from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator


def utc_now() -> datetime:
    """Current time as a timezone-aware UTC datetime."""
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    """Return ``value`` as an aware UTC datetime; naive input is taken to be UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


# Request field type: accepts naive or aware input, always yields aware UTC.
# SQLModel's UTCDateTime columns reject naive values, so API input uses this.
UTCDatetime = Annotated[datetime, AfterValidator(as_utc)]
