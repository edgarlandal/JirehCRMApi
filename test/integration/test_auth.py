import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm.attributes import set_committed_value

from app.core.database import get_async_db
from app.core.security import create_jwt_token
from app.modules.auth.infrastructure.persistence.models.refresh_token_model import (
    RefreshToken,
)
from app.modules.auth.infrastructure.persistence.repositories.sqlalchemy_refresh_token_repository import (
    RefreshTokenRepository,
)


@event.listens_for(RefreshToken, "load")
@event.listens_for(RefreshToken, "refresh")
def restore_timezone_lost_by_sqlite(token, *_):
    if token.expires_at.tzinfo is None:
        set_committed_value(token, "expires_at", token.expires_at.replace(tzinfo=UTC))


async def test_register_user(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "new@example.com",
            "password": "Password123!",
            "firstname": "New",
            "lastname": "User",
        },
    )
    assert response.status_code == 201
    assert response.json()["email"] == "new@example.com"
    assert response.json()["last_login_at"] is None
    assert "hashed_password" not in response.json()


async def test_expired_jwt_token(client, test_user):
    expired_token = create_jwt_token(
        data={"sub": test_user.email},
        expire_data=timedelta(seconds=-1),
        token_type="access",
    )
    response = await client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "El token expiró."


async def test_logout(client, user_token, refresh_token_string):
    response = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"refresh_token": refresh_token_string},
    )
    assert response.status_code == 200
    response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token_string}
    )
    assert response.status_code == 401


async def test_login_disabled_user(client, disabled_user):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": disabled_user.email, "password": "Password123!"},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Inactive user account"


async def test_login_and_get_profile(client, test_user):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": " Test@Example.COM ", "password": "Password123!"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = await client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["id"] == str(test_user.id)


async def test_session_survives_renewals_within_the_same_second(
    client, test_user, monkeypatch
):
    now = datetime.now(UTC)

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    monkeypatch.setattr(
        "app.modules.auth.infrastructure.security.tokens.datetime", FrozenDatetime
    )
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": test_user.email, "password": "Password123!"},
    )
    issued = [response.json()]
    for _ in range(2):
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": issued[-1]["refresh_token"]},
        )
        assert response.status_code == 200, response.text
        issued.append(response.json())

    for kind in ("access_token", "refresh_token"):
        assert len({tokens[kind] for tokens in issued}) == 3

    # Un token ya usado sigue cerrando la sesión.
    for token in (issued[0], issued[-1]):
        response = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": token["refresh_token"]}
        )
        assert response.status_code == 401


async def test_only_one_of_two_simultaneous_renewals_succeeds(
    client, engine_test, refresh_token_string, monkeypatch
):
    if engine_test.dialect.name != "postgresql":
        pytest.skip("Requiere bloqueos de fila; lo ejecuta verify_crm_migration")

    async def independent_session():
        async with async_sessionmaker(engine_test, expire_on_commit=False)() as session:
            yield session

    app = client._transport.app
    monkeypatch.setitem(app.dependency_overrides, get_async_db, independent_session)

    async def renew(token):
        return await client.post("/api/v1/auth/refresh", json={"refresh_token": token})

    both_read = asyncio.Barrier(2)
    get_by_hash = RefreshTokenRepository.get_by_hash

    async def read_together(self, token_hash):
        token = await get_by_hash(self, token_hash)
        await both_read.wait()
        return token

    with monkeypatch.context() as patch:
        patch.setattr(RefreshTokenRepository, "get_by_hash", read_together)
        responses = await asyncio.gather(
            renew(refresh_token_string), renew(refresh_token_string)
        )
    winner, loser = sorted(responses, key=lambda response: response.status_code)
    assert (winner.status_code, loser.status_code) == (200, 401)

    # La reutilización cierra también la sesión que obtuvo la otra petición.
    response = await renew(winner.json()["refresh_token"])
    assert response.status_code == 401
