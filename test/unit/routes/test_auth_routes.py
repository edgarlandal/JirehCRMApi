from app.modules.users.domain.entities.user import UserRole


async def test_public_registration_creates_regular_user(
    route_client, route_context, user_payload
):
    route_client.headers.pop("Authorization")

    response = await route_client.post("/api/v1/auth/register", json=user_payload)

    assert response.status_code == 201
    assert "hashed_password" not in response.json()
    created = route_context.users.create.await_args.args[0]
    assert created.email == user_payload["email"]
    assert created.role == UserRole.USER
    assert created.hashed_password != user_payload["password"]
