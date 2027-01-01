from app.modules.users.domain.enums import UserRole
from app.modules.users.infrastructure.persistence.models.user_model import User


async def test_admin_can_read_and_update_own_profile(
    client, admin_token, admin_user, test_user
):
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = await client.get("/api/v1/users/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == str(admin_user.id)

    response = await client.patch(
        "/api/v1/users/me", headers=headers, json={"firstname": "Updated Admin"}
    )
    assert response.status_code == 200
    assert response.json()["firstname"] == "Updated Admin"
    assert test_user.firstname == "Test"

    response = await client.patch(
        "/api/v1/users/me", headers=headers, json={"role": "user"}
    )
    assert response.status_code == 422


async def test_employee_lists_only_active_users_by_name(
    client, user_token, test_user, admin_user, db_session
):
    db_session.add(
        User(
            email="inactive@example.com",
            hashed_password="unused",
            firstname="Inactive",
            lastname="User",
            role=UserRole.USER,
            is_active=False,
        )
    )
    await db_session.commit()
    headers = {"Authorization": f"Bearer {user_token}"}

    response = await client.get("/api/v1/users/assignable", headers=headers)

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {"id": str(admin_user.id), "name": "Admin User"},
            {"id": str(test_user.id), "name": "Test User"},
        ],
        "total": 2,
        "limit": 20,
        "offset": 0,
    }
    response = await client.get(
        "/api/v1/users/assignable?limit=1&offset=1", headers=headers
    )
    assert [item["name"] for item in response.json()["items"]] == ["Test User"]
