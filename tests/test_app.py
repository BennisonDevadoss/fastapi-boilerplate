import pytest
from httpx import AsyncClient

from app.config.redis_client import redis_client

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


async def test_openapi_schema(client: AsyncClient) -> None:
    assert (await client.get("/openapi.json")).status_code == 200
