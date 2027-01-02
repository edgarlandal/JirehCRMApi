import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from argon2 import PasswordHasher, extract_parameters
from sqlalchemy import event, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm.attributes import set_committed_value

from app.core.database import get_async_db
from app.modules.auth.infrastructure.persistence.models.refresh_token_model import (
    RefreshToken,
)
from app.modules.auth.infrastructure.persistence.repositories.sqlalchemy_refresh_token_repository import (
    SQLAlchemyRefreshTokenRepository,
)
from app.modules.auth.infrastructure.services.jwt_token_service import create_jwt_token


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
    assert response.json()["last_login_at"] is not None


async def test_login_is_not_recorded_when_its_session_cannot_be_saved(
    client, db_session, test_user
):
    def fail(*_):
        raise SQLAlchemyError("fallo simulado")

    event.listen(RefreshToken, "before_insert", fail)
    try:
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": test_user.email, "password": "Password123!"},
        )
    finally:
        event.remove(RefreshToken, "before_insert", fail)

    assert response.status_code == 500
    await db_session.rollback()  # Como al cerrar la sesión de la petición.
    await db_session.refresh(test_user)
    assert test_user.last_login_at is None


async def test_session_survives_renewals_within_the_same_second(
    client, test_user, monkeypatch
):
    now = datetime.now(UTC)

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    monkeypatch.setattr(
        "app.modules.auth.infrastructure.services.jwt_token_service.datetime",
        FrozenDatetime,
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
    get_by_hash = SQLAlchemyRefreshTokenRepository.get_by_hash

    async def read_together(self, token_hash):
        token = await get_by_hash(self, token_hash)
        await both_read.wait()
        return token

    with monkeypatch.context() as patch:
        patch.setattr(SQLAlchemyRefreshTokenRepository, "get_by_hash", read_together)
        responses = await asyncio.gather(
            renew(refresh_token_string), renew(refresh_token_string)
        )
    winner, loser = sorted(responses, key=lambda response: response.status_code)
    assert (winner.status_code, loser.status_code) == (200, 401)

    # La reutilización cierra también la sesión que obtuvo la otra petición.
    response = await renew(winner.json()["refresh_token"])
    assert response.status_code == 401


@pytest.mark.parametrize(
    "email,password",
    [("test@example.com", "Incorrecta123!"), ("nadie@example.com", "Password123!")],
)
async def test_login_does_not_reveal_which_credential_failed(
    client, test_user, email, password, monkeypatch
):
    verified = []
    verify = PasswordHasher.verify

    def record(self, hashed_password, password):
        verified.append(extract_parameters(hashed_password))
        return verify(self, hashed_password, password)

    monkeypatch.setattr(PasswordHasher, "verify", record)
    response = await client.post(
        "/api/v1/auth/login", data={"username": email, "password": password}
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalids Credentials"}
    assert response.headers["WWW-Authenticate"] == "Bearer"
    # El mismo trabajo de Argon2: el tiempo tampoco distingue los casos.
    assert verified == [extract_parameters(test_user.hashed_password)]


async def test_only_a_saved_refresh_token_renews_the_session(
    client, test_user, user_token, refresh_token_string
):
    unsaved = create_jwt_token(
        data={"sub": test_user.email, "family_id": "x"},
        expire_data=timedelta(days=1),
        token_type="refresh",
    )
    for token, detail, challenge in (
        ("invalido", "El token es inválido.", "Bearer"),
        (user_token, "Tipo de token inválido: se esperaba refresh.", "Bearer"),
        (unsaved, "Invalid or untrusted refresh token", None),
    ):
        response = await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": token}
        )
        assert response.status_code == 401
        assert response.json() == {"detail": detail}
        assert response.headers.get("WWW-Authenticate") == challenge

    response = await client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {refresh_token_string}"}
    )
    assert response.status_code == 401
    assert response.json() == {"detail": "Tipo de token inválido: se esperaba access."}
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "change,detail",
    [
        ("used", "Security alert: Refresh token reuse detected. All sessions revoked."),
        ("expired", "Refresh token expired"),
        ("inactive", "User not found or inactive"),
    ],
)
async def test_refresh_is_rejected_when_the_session_is_no_longer_valid(
    client, db_session, test_user, refresh_token_string, change, detail
):
    saved = await db_session.scalar(select(RefreshToken))
    if change == "used":
        saved.used_at = datetime.now(UTC)
    elif change == "expired":
        saved.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    else:
        test_user.is_active = False
    await db_session.commit()

    response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token_string}
    )
    assert response.status_code == 401
    assert response.json() == {"detail": detail}
    await db_session.refresh(saved)
    assert saved.revoked is (change == "used")


async def test_logout_can_be_repeated_but_rejects_unknown_tokens(
    client, refresh_token_string
):
    for token, status, detail in (
        (refresh_token_string, 200, "Successfully logged out"),
        (refresh_token_string, 200, "Successfully logged out"),
        ("desconocido", 400, "Invalid or expired refresh token"),
    ):
        response = await client.post(
            "/api/v1/auth/logout", json={"refresh_token": token}
        )
        assert response.status_code == status
        assert response.json() == {"detail": detail}
