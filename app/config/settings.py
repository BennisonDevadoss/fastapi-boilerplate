import os
from pathlib import Path

from pydantic import EmailStr, Field, PostgresDsn, RedisDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from .constants import ENVIRONMENT_TYPE

ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = (
    ROOT_DIR / f".env.{os.getenv('ENVIRONMENT', ENVIRONMENT_TYPE.DEVELOPMENT.value)}"
)


class Settings(BaseSettings):
    """Application settings.

    Read from environment variables first, then from ``.env.<ENVIRONMENT>``.
    Anything without a default is required: the app refuses to start without it.
    """

    model_config = SettingsConfigDict(
        env_file=ENV_PATH,
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",  # the env file also holds docker-compose variables
        hide_input_in_errors=True,  # startup errors must not print secrets
    )

    APP_NAME: str = Field(default="FastAPI Boilerplate")
    DEBUG: bool = Field(default=False)
    LOG_LEVEL: str = Field(default="INFO")
    ENVIRONMENT: ENVIRONMENT_TYPE = Field(default=ENVIRONMENT_TYPE.DEVELOPMENT)

    # Comma-separated list of origins
    ALLOWED_ORIGIN: str = Field(default="http://localhost:3000")

    DATABASE_URL: PostgresDsn
    DATABASE_POOL_SIZE: int = Field(default=10, ge=1)
    DATABASE_MAX_OVERFLOW: int = Field(default=20, ge=0)
    SHOW_SQL_ALCHEMY_QUERIES: bool = Field(default=False)

    ALGORITHM: str = Field(default="HS256")
    JWT_SECRET_KEY: SecretStr = Field(min_length=32)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, gt=0)

    REDIS_BASE_URL: RedisDsn = Field(default=RedisDsn("redis://localhost:6379/0"))
    MAX_RETRIES: int = Field(default=3, ge=0)

    FIRST_ADMIN_EMAIL: EmailStr | None = Field(default=None)
    FIRST_ADMIN_PASSWORD: SecretStr | None = Field(default=None, min_length=8)

    @property
    def ASYNC_DATABASE_URL(self) -> str:
        """``DATABASE_URL`` with the asyncpg driver, whatever scheme was given."""
        _, _, rest = str(self.DATABASE_URL).partition("://")
        return f"postgresql+asyncpg://{rest}"

    @property
    def ALLOWED_ORIGINS(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGIN.split(",") if o.strip()]

    @property
    def IS_PRODUCTION(self) -> bool:
        return self.ENVIRONMENT == ENVIRONMENT_TYPE.PRODUCTION


SETTINGS = Settings()  # type: ignore
