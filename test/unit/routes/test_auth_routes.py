from app.modules.users.presentation.http.schemas.user import UserCreate


async def test_public_registration_uses_user_service(
    route_client, route_context, user_payload
):
    route_client.headers.pop("Authorization")

    response = await route_client.post("/api/v1/auth/register", json=user_payload)

    assert response.status_code == 201
    assert "hashed_password" not in response.json()
    route_context.user_service.register_user.assert_awaited_once_with(
        UserCreate(**user_payload)
    )
