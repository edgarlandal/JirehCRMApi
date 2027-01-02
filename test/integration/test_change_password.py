import asyncio
import json

import pytest
from argon2 import PasswordHasher
from loguru import logger
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from app.modules.auth.infrastructure.persistence.models.refresh_token_model import (
    RefreshToken,
)
from app.modules.auth.infrastructure.persistence.repositories.sqlalchemy_refresh_token_repository import (
    SQLAlchemyRefreshTokenRepository,
)
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_user_repository import (
    SQLAlchemyUserRepository,
)

CURRENT = "Password123!"
NEW = "  Nueva Clave 456  "  # Los espacios forman parte de la contraseña.
WRONG_CURRENT = {
    "error": "Validation Error",
    "details": [
        {
            "field": "body -> current_password",
            "message": "Current password is incorrect",
        }
    ],
}


@pytest.fixture
def change(client, user_token):
    async def send(current=CURRENT, new=NEW, token=user_token, **extra):
        return await client.post(
            "/api/v1/users/me/password",
            headers={"Authorization": f"Bearer {token}"} if token else {},
            json={"current_password": current, "new_password": new, **extra},
        )

    return send


@pytest.fixture
def login(client):
    async def send(password):
        return await client.post(
            "/api/v1/auth/login",
            data={"username": "test@example.com", "password": password},
        )

    return send


@pytest.fixture
def renew(client):
    async def send(refresh_token):
        return await client.post(
            "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
        )

    return send


async def test_new_password_replaces_the_old_one_and_every_session(
    client, change, login, renew, refresh_token_string
):
    other_device = (await login(CURRENT)).json()["refresh_token"]

    response = await change()
    assert response.status_code == 200, response.text
    session = response.json()
    assert set(session) == {"access_token", "refresh_token", "token_type"}

    for old in (refresh_token_string, other_device):
        assert (await renew(old)).status_code == 401
    assert (await renew(session["refresh_token"])).status_code == 200
    me = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {session['access_token']}"},
    )
    assert me.status_code == 200

    assert (await login(CURRENT)).status_code == 400
    assert (await login(NEW)).status_code == 200


async def test_access_tokens_issued_before_the_change_stop_working(
    client, change, login, renew, user_token
):
    async def profile(access_token):
        response = await client.get(
            "/api/v1/users/me", headers={"Authorization": f"Bearer {access_token}"}
        )
        return response.status_code

    signed_in = (await login(CURRENT)).json()
    renewed = (await renew(signed_in["refresh_token"])).json()
    old_tokens = [signed_in["access_token"], renewed["access_token"]]
    assert [await profile(token) for token in old_tokens] == [200, 200]

    session = (await change(token=renewed["access_token"])).json()
    assert [await profile(token) for token in old_tokens] == [401, 401]
    assert await profile(session["access_token"]) == 200
    session = (await renew(session["refresh_token"])).json()
    assert await profile(session["access_token"]) == 200

    # Emitido antes de que existiera la huella: se acepta hasta que caduque.
    assert await profile(user_token) == 200


async def test_wrong_current_password_changes_nothing(
    change, login, renew, refresh_token_string
):
    response = await change(current="Incorrecta123!")
    assert response.status_code == 422
    assert response.json() == WRONG_CURRENT
    assert (await login(CURRENT)).status_code == 200
    assert (await renew(refresh_token_string)).status_code == 200


@pytest.mark.parametrize(
    "body,field,message",
    [
        ({"new": CURRENT}, "new_password", "New password must be different"),
        ({"new": "Corta1"}, "new_password", None),
        ({"new": "sin-mayuscula-1"}, "new_password", None),
        ({"new": "SIN-MINUSCULA-1"}, "new_password", None),
        ({"new": "Sin-numeros"}, "new_password", None),
        ({"new": "Aa1" + "x" * 126}, "new_password", None),
        ({"current": "x" * 129}, "current_password", None),
        ({"user_id": "otro"}, "user_id", None),
    ],
)
async def test_rejected_body_names_its_field(change, login, body, field, message):
    response = await change(**body)
    assert response.status_code == 422
    assert response.json()["error"] == "Validation Error"
    [detail] = response.json()["details"]
    assert detail["field"] == f"body -> {field}"
    if message:
        assert detail["message"] == message
    assert (await login(CURRENT)).status_code == 200


async def test_an_old_password_outside_the_policy_can_be_replaced(
    change, db_session, test_user
):
    test_user.hashed_password = PasswordHasher().hash("vieja")
    await db_session.commit()
    assert (await change(current="vieja")).status_code == 200


async def test_requires_an_active_user(change, db_session, test_user, user_token):
    for token in (None, "invalido"):
        assert (await change(token=token)).status_code == 401
    test_user.is_active = False
    await db_session.commit()
    assert (await change(token=user_token)).status_code == 400


async def test_failure_halfway_changes_nothing(
    change, db_session, login, renew, refresh_token_string
):
    def fail(*_):
        raise SQLAlchemyError("fallo simulado")

    event.listen(RefreshToken, "before_insert", fail)
    try:
        response = await change()
    finally:
        event.remove(RefreshToken, "before_insert", fail)
    assert response.status_code == 500

    await db_session.rollback()  # Como al cerrar la sesión de la petición.
    assert (await login(CURRENT)).status_code == 200
    assert (await renew(refresh_token_string)).status_code == 200


async def test_attempts_are_limited_per_user(change, admin_token):
    attempts = [(await change(current="Incorrecta123!")).status_code for _ in range(6)]
    assert attempts == [422] * 5 + [429]
    # Comparten dirección, pero no cupo.
    response = await change(current="Incorrecta123!", token=admin_token)
    assert response.status_code == 422


async def test_attempts_are_logged_without_private_data(change, test_user):
    user_id, email = str(test_user.id), test_user.email
    records = []
    sink = logger.add(lambda message: records.append(message.record), level="INFO")
    try:
        await change(current="Incorrecta123!")
        session = (await change()).json()
    finally:
        logger.remove(sink)

    events = [
        record["extra"]
        for record in records
        if str(record["extra"].get("event")).startswith("auth.password_change")
    ]
    assert events == [
        {
            **events[0],
            "event": "auth.password_change_failed",
            "reason": "incorrect_current_password",
            "user_id": user_id,
        },
        {**events[1], "event": "auth.password_changed", "user_id": user_id},
    ]
    logged = json.dumps([[r["message"], r["extra"]] for r in records], default=str)
    for private in (email, CURRENT, NEW, "Incorrecta123!", *session.values()):
        assert private == "bearer" or private not in logged


async def test_only_one_of_two_simultaneous_changes_succeeds(
    independent_sessions, change, login, monkeypatch
):
    both_verified = asyncio.Barrier(2)
    replace_password = SQLAlchemyUserRepository.replace_password

    async def replace_together(self, *args):
        await both_verified.wait()
        return await replace_password(self, *args)

    monkeypatch.setattr(SQLAlchemyUserRepository, "replace_password", replace_together)
    passwords = ("Primera-123", "Segunda-123")
    responses = await asyncio.gather(*(change(new=new) for new in passwords))

    assert sorted(response.status_code for response in responses) == [200, 422]
    for password, response in zip(passwords, responses, strict=True):
        if response.status_code == 422:
            assert response.json() == WRONG_CURRENT
        expected = 200 if response.status_code == 200 else 400
        assert (await login(password)).status_code == expected


async def test_renewal_started_during_the_change_is_rejected(
    independent_sessions, change, renew, refresh_token_string, monkeypatch
):
    revoke_all = SQLAlchemyRefreshTokenRepository.revoke_all
    renewals = []

    async def revoke_while_renewing(self, *args):
        renewals.append(asyncio.create_task(renew(refresh_token_string)))
        await asyncio.sleep(0.3)
        assert not renewals[0].done()  # Espera a que termine el cambio.
        await revoke_all(self, *args)

    monkeypatch.setattr(
        SQLAlchemyRefreshTokenRepository, "revoke_all", revoke_while_renewing
    )
    response = await change()
    assert response.status_code == 200
    assert (await renewals[0]).status_code == 401
    assert (await renew(response.json()["refresh_token"])).status_code == 200


async def test_change_revokes_a_renewal_that_was_about_to_finish(
    independent_sessions, change, renew, refresh_token_string, monkeypatch
):
    rotate = SQLAlchemyRefreshTokenRepository.rotate
    changes = []

    async def rotate_slowly(self, *args):
        commit = self.db.commit

        async def commit_late():
            changes.append(asyncio.create_task(change()))
            await asyncio.sleep(0.5)
            assert not changes[0].done()  # Espera a que termine la renovación.
            await commit()

        self.db.commit = commit_late
        return await rotate(self, *args)

    with monkeypatch.context() as patch:
        patch.setattr(SQLAlchemyRefreshTokenRepository, "rotate", rotate_slowly)
        renewed = await renew(refresh_token_string)
        changed = await changes[0]
    assert (renewed.status_code, changed.status_code) == (200, 200)
    assert (await renew(renewed.json()["refresh_token"])).status_code == 401
    assert (await renew(changed.json()["refresh_token"])).status_code == 200


async def test_login_verified_before_the_change_does_not_open_a_session(
    independent_sessions, change, login, monkeypatch
):
    record_login = SQLAlchemyUserRepository.record_login

    async def record_after_change(self, *args):
        assert (await change()).status_code == 200
        return await record_login(self, *args)

    monkeypatch.setattr(SQLAlchemyUserRepository, "record_login", record_after_change)
    response = await login(CURRENT)
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalids Credentials"}
