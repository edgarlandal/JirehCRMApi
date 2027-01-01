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
