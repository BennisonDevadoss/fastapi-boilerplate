from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


def format_validation_error(error: dict) -> str:
    """Turn a Pydantic error into ``field.path: message``."""
    # The first item is where the value came from: body, query, path...
    field = ".".join(str(part) for part in error["loc"][1:])
    return f"{field}: {error['msg']}" if field else error["msg"]


def internal_error_response() -> JSONResponse:
    """The response to any unhandled exception. Never reveals the cause."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "errors": ["Sorry, something went wrong on our end! Please try again later"]
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Give every error the same shape: ``{"errors": ["..."]}``."""

    @app.exception_handler(RequestValidationError)
    async def _(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"errors": [format_validation_error(e) for e in exc.errors()]},
        )

    # Starlette's class, so router-level 404/405 responses are covered as well
    @app.exception_handler(HTTPException)
    async def _(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"errors": [exc.detail]},
            headers=exc.headers,
        )

    # Fallback for errors raised outside LoggerMiddleware, which handles the rest
    @app.exception_handler(Exception)
    async def _(*_) -> JSONResponse:
        return internal_error_response()
