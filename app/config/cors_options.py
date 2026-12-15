from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .settings import SETTINGS


def configure_cors(app_: FastAPI) -> None:
    origins = SETTINGS.ALLOWED_ORIGINS
    app_.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["*"],
        allow_headers=["*"],
        # Never allow credentials from any origin
        allow_credentials="*" not in origins,
        expose_headers=["x-trace-id"],
    )
