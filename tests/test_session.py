from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config.models import User
from app.utils import token_utils
from app.utils.datetime_utils import utc_now

from .conftest import PASSWORD, auth_headers

pytestmark = pytest.mark.anyio


async def test_signup_then_signin(client: AsyncClient) -> None:
    response = await client.post(
        "/v1/auth/signup",
        json={"first_name": "Ada", "email": "Ada@Example.com", "password": PASSWORD},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "ada@example.com"
    assert body["role"] == {"name": "member"}
    assert "encrypted_password" not in body
    assert "id" not in body

    response = await client.post(
        "/v1/auth/signin", json={"email": "ADA@example.com", "password": PASSWORD}
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = await client.get(
        "/v1/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["last_sign_in_at"] is not None


async def test_signup_cannot_choose_role(client: AsyncClient) -> None:
    response = await client.post(
        "/v1/auth/signup",
        json={
            "first_name": "Eve",
            "email": "eve@example.com",
            "password": PASSWORD,
            "role": "admin",
        },
    )
    assert response.json()["role"] == {"name": "member"}


async def test_signup_duplicate_email(client: AsyncClient, member: User) -> None:
    response = await client.post(
        "/v1/auth/signup",
        json={"first_name": "Dup", "email": member.email, "password": PASSWORD},
    )
    assert response.status_code == 409


async def test_signup_validation_error_names_the_field(client: AsyncClient) -> None:
    response = await client.post(
        "/v1/auth/signup",
        json={"first_name": "Ada", "email": "ada@example.com", "password": "short"},
    )
    assert response.status_code == 422
    assert response.json()["errors"][0].startswith("password: ")


@pytest.mark.parametrize(
    "fields",
    [
        {"first_name": "   "},
        {"first_name": "a\x00b"},
        {"last_name": "a\x00b"},
        {"mobile_no": "1\x002"},
    ],
)
async def test_signup_rejects_blank_and_nul_text(
    client: AsyncClient, fields: dict[str, str]
) -> None:
    user = {"first_name": "Ada", "email": "ada@example.com", "password": PASSWORD}
    response = await client.post("/v1/auth/signup", json=user | fields)
    assert response.status_code == 422


async def test_signin_failures_are_indistinguishable(
    client: AsyncClient, member: User
) -> None:
    responses = [
        await client.post("/v1/auth/signin", json={"email": email, "password": "wrong"})
        for email in (member.email, "unknown@example.com")
    ]
    assert [r.status_code for r in responses] == [401, 401]
    assert responses[0].json() == responses[1].json()


async def test_inactive_user_is_rejected(
    client: AsyncClient, session: AsyncSession, member: User
) -> None:
    member.is_active = False
    session.add(member)
    await session.commit()

    response = await client.get("/v1/users/me", headers=auth_headers(member))
    assert response.status_code == 401
    response = await client.post(
        "/v1/auth/signin", json={"email": member.email, "password": PASSWORD}
    )
    assert response.status_code == 401


async def test_signout_revokes_token(client: AsyncClient, member: User) -> None:
    headers = auth_headers(member)
    assert (await client.post("/v1/auth/signout", headers=headers)).status_code == 200
    assert (await client.get("/v1/users/me", headers=headers)).status_code == 401


async def test_change_password(client: AsyncClient, member: User) -> None:
    headers = auth_headers(member)
    response = await client.put(
        "/v1/auth/password",
        headers=headers,
        json={"old_password": "wrong", "new_password": "NewPass@123"},
    )
    assert response.status_code == 400

    response = await client.put(
        "/v1/auth/password",
        headers=headers,
        json={"old_password": PASSWORD, "new_password": "NewPass@123"},
    )
    assert response.status_code == 200
    assert (await client.get("/v1/users/me", headers=headers)).status_code == 401

    response = await client.post(
        "/v1/auth/signin", json={"email": member.email, "password": "NewPass@123"}
    )
    assert response.status_code == 200


async def test_missing_invalid_and_expired_tokens(
    client: AsyncClient, member: User, monkeypatch
) -> None:
    response = await client.get("/v1/users/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"

    response = await client.get(
        "/v1/users/me", headers={"Authorization": "Bearer nonsense"}
    )
    assert response.status_code == 401

    monkeypatch.setattr(token_utils, "utc_now", lambda: utc_now() - timedelta(days=1))
    response = await client.get("/v1/users/me", headers=auth_headers(member))
    assert response.status_code == 401
