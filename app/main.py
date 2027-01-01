from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.routing import APIRoute

from app.config.cors_options import configure_cors
from app.config.database import engine
from app.config.redis_client import redis_client
from app.config.settings import SETTINGS
from app.exceptions.http_exception_filter import register_exception_handlers
from app.middlewares.logger_middleware import LoggerMiddleware
from app.middlewares.security_headers_middleware import SecurityHeadersMiddleware
from app.routers.health_router import health_router
from app.routers.v1.router import v1_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    yield
    await redis_client.aclose()
    await engine.dispose()


def generate_operation_id(route: APIRoute) -> str:
    """Name operations after their function, for readable generated API clients.

    Path operation functions therefore need unique names across all routers.
    """
    return route.name


def create_app() -> FastAPI:
    app = FastAPI(
        debug=SETTINGS.DEBUG,
        title=SETTINGS.APP_NAME,
        version="0.1.0",
        lifespan=lifespan,
        generate_unique_id_function=generate_operation_id,
        # Also disables /docs and /redoc
        openapi_url=None if SETTINGS.IS_PRODUCTION else "/openapi.json",
    )

    app.add_middleware(LoggerMiddleware)
    configure_cors(app)
    app.add_middleware(SecurityHeadersMiddleware)
    register_exception_handlers(app)

    app.include_router(health_router)
    app.include_router(v1_router)

    return app


app = create_app()
