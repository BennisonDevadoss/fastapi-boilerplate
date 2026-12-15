from fastapi import APIRouter
from sqlmodel import select

from app.config.database import SessionDep
from app.config.logger import logger
from app.config.redis_client import redis_client
from app.exceptions.custom_errors import ServiceUnavailableException
from app.schemas.v1.common_schema import MessageResponse

health_router = APIRouter(prefix="/health", tags=["Health"])


@health_router.get("", summary="Liveness: the process is up")
async def get_health() -> MessageResponse:
    return MessageResponse(message="ok")


@health_router.get("/ready", summary="Readiness: PostgreSQL and Redis are reachable")
async def get_readiness(session: SessionDep) -> MessageResponse:
    try:
        await session.exec(select(1))
        await redis_client.ping()
    except Exception as e:
        logger.error(f"Readiness check failed: {e!r}")
        raise ServiceUnavailableException("Service is not ready") from e
    return MessageResponse(message="ok")
