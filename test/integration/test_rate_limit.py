from uuid import uuid4

ORIGIN = "http://localhost:3000"


async def test_login_limit_ignores_forged_client_address(client):
    async def login(attempt):
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "nobody@example.com", "password": "wrong"},
            headers={"X-Forwarded-For": f"198.51.100.{attempt}"},
        )
        return response.status_code

    assert [await login(attempt) for attempt in range(6)] == [400] * 5 + [429]


async def test_general_limit_is_readable_by_browser_and_spares_health(client):
    for _ in range(100):
        response = await client.get(f"/api/v1/customers/{uuid4()}")
        assert response.status_code == 401

    response = await client.get(
        f"/api/v1/customers/{uuid4()}", headers={"Origin": ORIGIN}
    )
    assert response.status_code == 429
    assert "error" in response.json()
    assert response.headers["access-control-allow-origin"] == ORIGIN

    for _ in range(101):
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
