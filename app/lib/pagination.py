import math

from pydantic import BaseModel, Field


class PaginationParams(BaseModel):
    """Base for list endpoints' query parameters."""

    page: int = Field(default=1, ge=1, le=1_000_000)
    per_page: int = Field(default=20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.per_page


class PaginationMeta(BaseModel):
    total: int
    per_page: int
    total_pages: int
    current_page: int
    next_page: int | None
    prev_page: int | None


class PaginatedResponse[T](BaseModel):
    """Response envelope for list endpoints."""

    items: list[T]
    pagination: PaginationMeta


def build_pagination(total: int, params: PaginationParams) -> PaginationMeta:
    total_pages = math.ceil(total / params.per_page)
    return PaginationMeta(
        total=total,
        per_page=params.per_page,
        total_pages=total_pages,
        current_page=params.page,
        next_page=params.page + 1 if params.page < total_pages else None,
        prev_page=params.page - 1 if params.page > 1 else None,
    )
