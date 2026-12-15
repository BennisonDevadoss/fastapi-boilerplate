from fastapi import APIRouter

from app.schemas.v1.common_schema import ErrorResponse

from .session_router import session_router
from .user_router import user_router

v1_router = APIRouter(
    prefix="/v1",
    # Document the real error shape instead of FastAPI's default one
    responses={
        "4XX": {"model": ErrorResponse, "description": "Client error"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)

v1_router.include_router(session_router)
v1_router.include_router(user_router)
