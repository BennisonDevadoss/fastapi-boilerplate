import pytest
from httpx import AsyncClient

from app.config.database import engine
from app.config.logger import logger
from app.config.models import User
from app.config.redis_client import redis_client
from app.config.settings import SETTINGS
from app.repositories import UserRepository

from .conftest import auth_headers

pytestmark = pytest.mark.anyio


async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200


async def test_readiness(client: AsyncClient, monkeypatch) -> None:
    async def ping() -> bool:
        return True

    monkeypatch.setattr(redis_client, "ping", ping)
    assert (await client.get("/health/ready")).status_code == 200

    async def failing_ping() -> bool:
        raise ConnectionError

    monkeypatch.setattr(redis_client, "ping", failing_ping)
    assert (await client.get("/health/ready")).status_code == 503


async def test_unknown_route_uses_error_envelope(client: AsyncClient) -> None:
    response = await client.get("/nope")
    assert response.status_code == 404
    assert response.json() == {"errors": ["Not Found"]}


async def test_trace_id(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"x-trace-id": "abc-123"})
    assert response.headers["x-trace-id"] == "abc-123"

    # Malformed IDs are replaced
    response = await client.get("/health", headers={"x-trace-id": "{bad} <red>"})
    assert response.status_code == 200
    assert response.headers["x-trace-id"] != "{bad} <red>"


async def test_unhandled_error_keeps_cors_and_trace_headers(
    client: AsyncClient, member: User, monkeypatch
) -> None:
    async def fail(*_) -> None:
        raise RuntimeError("secret detail")

    monkeypatch.setattr(UserRepository, "get_by_public_id", fail)
    origin = SETTINGS.ALLOWED_ORIGINS[0]
    response = await client.get(
        "/v1/users/me",
        headers=auth_headers(member) | {"origin": origin, "x-trace-id": "abc-123"},
    )
    assert response.status_code == 500
    assert "secret detail" not in response.text
    assert response.headers["access-control-allow-origin"] == origin
    assert response.headers["x-trace-id"] == "abc-123"


async def test_path_cannot_forge_log_lines(client: AsyncClient) -> None:
    messages: list[str] = []
    handler_id = logger.add(messages.append, format="{message}")
    try:
        await client.get("/nope%0AFORGED")
    finally:
        logger.remove(handler_id)
    assert not any("\nFORGED" in message for message in messages)


async def test_openapi_schema(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")
    assert response.status_code == 200

    operation_ids = [
        operation["operationId"]
        for path in response.json()["paths"].values()
        for operation in path.values()
    ]
    assert "signin_user" in operation_ids
    assert len(operation_ids) == len(set(operation_ids))


async def test_security_headers(client: AsyncClient) -> None:
    response = await client.get("/v1/users/me")
    assert response.status_code == 401
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]

    # The API reference needs its scripts
    docs = await client.get("/docs")
    assert docs.status_code == 200
    assert "Content-Security-Policy" not in docs.headers


def test_database_errors_hide_values() -> None:
    assert engine.sync_engine.hide_parameters
