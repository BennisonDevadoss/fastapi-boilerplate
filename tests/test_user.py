import pytest
from httpx import AsyncClient

from app.config.models import User

from .conftest import PASSWORD, auth_headers

pytestmark = pytest.mark.anyio


async def test_update_profile(client: AsyncClient, member: User) -> None:
    response = await client.patch(
        "/v1/users/me", headers=auth_headers(member), json={"last_name": "Lovelace"}
    )
    assert response.status_code == 200
    assert response.json()["last_name"] == "Lovelace"
    assert response.json()["first_name"] == "Test"


async def test_update_profile_rejects_null_for_required_column(
    client: AsyncClient, member: User
) -> None:
    response = await client.patch(
        "/v1/users/me", headers=auth_headers(member), json={"first_name": None}
    )
    assert response.status_code == 422


async def test_update_user_null_handling(
    client: AsyncClient, admin: User, member: User
) -> None:
    url = f"/v1/users/{member.public_id}"
    for field in ("first_name", "role", "is_active"):
        response = await client.patch(
            url, headers=auth_headers(admin), json={field: None}
        )
        assert response.status_code == 422
        assert f"{field} must not be null" in response.json()["errors"][0]

    response = await client.patch(
        url, headers=auth_headers(admin), json={"last_name": None}
    )
    assert response.status_code == 200
    assert response.json()["last_name"] is None


async def test_member_cannot_manage_users(client: AsyncClient, member: User) -> None:
    headers = auth_headers(member)
    url = f"/v1/users/{member.public_id}"
    assert (await client.get("/v1/users", headers=headers)).status_code == 403
    assert (await client.get(url, headers=headers)).status_code == 403
    assert (await client.patch(url, headers=headers, json={})).status_code == 403
    assert (await client.delete(url, headers=headers)).status_code == 403


async def test_list_users(client: AsyncClient, admin: User, member: User) -> None:
    headers = auth_headers(admin)

    response = await client.get("/v1/users?per_page=1", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 1
    assert body["pagination"] == {
        "total": 2,
        "per_page": 1,
        "total_pages": 2,
        "current_page": 1,
        "next_page": 2,
        "prev_page": None,
    }

    for query, expected in {
        "role=member": [member.email],
        "q=ADMIN@": [admin.email],
        "q=%25": [],  # wildcards are escaped
        "is_active=false": [],
    }.items():
        response = await client.get(f"/v1/users?{query}", headers=headers)
        assert [u["email"] for u in response.json()["items"]] == expected, query


async def test_list_users_rejects_nul_in_search(
    client: AsyncClient, admin: User
) -> None:
    response = await client.get("/v1/users?q=%00", headers=auth_headers(admin))
    assert response.status_code == 422


async def test_admin_manages_user(client: AsyncClient, admin: User) -> None:
    headers = auth_headers(admin)
    new_user = {"first_name": "Bob", "email": "bob@example.com", "password": PASSWORD}

    response = await client.post("/v1/users", headers=headers, json=new_user)
    assert response.status_code == 201
    url = f"/v1/users/{response.json()['public_id']}"

    response = await client.patch(
        url, headers=headers, json={"role": "admin", "is_active": False}
    )
    assert response.status_code == 200
    assert response.json()["role"] == {"name": "admin"}
    assert response.json()["is_active"] is False

    assert (await client.delete(url, headers=headers)).status_code == 204
    assert (await client.get(url, headers=headers)).status_code == 404

    # The email of a deleted user can be used again
    response = await client.post("/v1/users", headers=headers, json=new_user)
    assert response.status_code == 201


async def test_admin_cannot_lock_themselves_out(
    client: AsyncClient, admin: User
) -> None:
    headers = auth_headers(admin)
    url = f"/v1/users/{admin.public_id}"
    response = await client.patch(url, headers=headers, json={"is_active": False})
    assert response.status_code == 400
    assert (await client.delete(url, headers=headers)).status_code == 400
