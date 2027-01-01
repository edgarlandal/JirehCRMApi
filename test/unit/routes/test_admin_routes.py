"""Isolated HTTP tests for the admin router."""

from uuid import UUID

import pytest

from app.modules.users.domain.entities.user import UserRole


async def test_create_user(route_client, route_context, user_payload):
    response = await route_client.post("/api/v1/admin", json=user_payload)
    assert response.status_code == 201
    assert response.json()["id"] == str(route_context.target.id)
    assert "hashed_password" not in response.json()
    assert "password" not in response.json()
    created = route_context.users.create.await_args.args[0]
    assert created.email == user_payload["email"]
    assert created.role == UserRole.USER
    assert created.hashed_password != user_payload["password"]


async def test_list_users(route_client, route_context):
    route_context.users.get_all.return_value = ([route_context.target], 8)
    response = await route_client.get("/api/v1/admin?limit=2&offset=3")
    assert response.status_code == 200
    data = response.json()
    assert (data["total"], data["limit"], data["offset"]) == (8, 2, 3)
    assert data["items"][0]["id"] == str(route_context.target.id)
    assert "hashed_password" not in data["items"][0]
    route_context.users.get_all.assert_awaited_once_with(3, 2)


async def test_get_user(route_client, route_context):
    user_id = str(route_context.target.id)
    response = await route_client.get(f"/api/v1/admin/{user_id}")
    assert response.status_code == 200
    assert response.json()["id"] == user_id


async def test_update_user(route_client, route_context):
    payload = {
        "firstname": "Updated",
        "role": "admin",
        "is_active": False,
        "is_verified": True,
    }
    user_id = str(route_context.target.id)
    response = await route_client.patch(f"/api/v1/admin/{user_id}", json=payload)
    assert response.status_code == 200
    assert all(response.json()[name] == value for name, value in payload.items())
    route_context.users.update.assert_awaited_once_with(route_context.target, payload)


async def test_delete_user(route_client, route_context):
    user_id = str(route_context.target.id)
    response = await route_client.delete(f"/api/v1/admin/{user_id}")
    assert response.status_code == 204
    assert response.content == b""
    route_context.users.delete.assert_awaited_once_with(route_context.target)


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
async def test_user_not_found(route_client, route_context, method):
    missing_id = UUID("33333333-3333-4333-8333-333333333333")
    kwargs = {"json": {"firstname": "Updated"}} if method == "PATCH" else {}
    response = await route_client.request(
        method, f"/api/v1/admin/{missing_id}", **kwargs
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"
    route_context.users.update.assert_not_awaited()
    route_context.users.delete.assert_not_awaited()


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
async def test_invalid_uuid_does_not_reach_storage(route_client, route_context, method):
    kwargs = {"json": {}} if method == "PATCH" else {}
    response = await route_client.request(method, "/api/v1/admin/not-a-uuid", **kwargs)
    assert response.status_code == 422
    assert route_context.users.mock_calls == []


@pytest.mark.parametrize(
    "payload",
    [
        {"role": "owner"},
        {"role": None},
        {"is_active": None},
        {"is_verified": None},
        {"firstname": " "},
        {"password": "Changed123!"},
    ],
)
async def test_invalid_update_does_not_reach_storage(
    route_client, route_context, payload
):
    response = await route_client.patch(
        f"/api/v1/admin/{route_context.target.id}", json=payload
    )
    assert response.status_code == 422
    route_context.users.update.assert_not_awaited()


async def test_duplicate_email_error(route_client, route_context, user_payload):
    route_context.users.get_by_email.return_value = route_context.target
    response = await route_client.post("/api/v1/admin", json=user_payload)
    assert response.status_code == 400
    assert response.json()["detail"] == "Email is registerd"
    route_context.users.create.assert_not_awaited()
