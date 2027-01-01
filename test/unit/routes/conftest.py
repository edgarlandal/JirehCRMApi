from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Annotated
from unittest.mock import create_autospec
from uuid import UUID

import pytest
import pytest_asyncio
from fastapi import Depends
from httpx import ASGITransport, AsyncClient

from app.core.database import get_async_db
from app.main import create_app
from app.modules.auth.presentation.http.dependencies import (
    get_current_user,
    oauth_scheme,
)
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.modules.users.domain.repositories.user_repository import UserRepository
from app.modules.users.presentation.http.dependencies import get_user_repository


@pytest.fixture
def user_payload():
    return {
        "email": "new@example.com",
        "password": "Password123!",
        "firstname": "New",
        "lastname": "User",
    }


@pytest.fixture
def route_context():
    created_at = datetime(2026, 10, 19, tzinfo=UTC)
    actor = User(
        id=UUID("11111111-1111-4111-8111-111111111111"),
        email="actor@example.com",
        hashed_password="must-not-appear-in-responses",
        firstname="Actor",
        lastname="User",
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=False,
        created_at=created_at,
        updated_at=created_at,
    )
    target = replace(
        actor,
        id=UUID("22222222-2222-4222-8222-222222222222"),
        email="new@example.com",
        firstname="New",
        role=UserRole.USER,
    )
    users = create_autospec(UserRepository, instance=True, spec_set=True)
    users.get_by_email.return_value = None
    users.get_by_id.side_effect = {actor.id: actor, target.id: target}.get
    users.create.return_value = target
    users.update.side_effect = lambda user, values: replace(user, **values)

    app = create_app()
    app.state.limiter.reset()

    async def current_user(token: Annotated[str, Depends(oauth_scheme)]):
        # Keep the real Bearer requirement, active-user check, and RoleChecker.
        # JWT decoding and database lookup belong to the authentication tests.
        return actor

    async def forbid_database():
        raise AssertionError("Endpoint unit tests must not access the database")

    app.dependency_overrides.update(
        {
            get_current_user: current_user,
            get_user_repository: lambda: users,
            get_async_db: forbid_database,
        }
    )
    try:
        yield SimpleNamespace(
            app=app,
            actor=actor,
            target=target,
            users=users,
        )
    finally:
        app.dependency_overrides.clear()
        app.state.limiter.reset()


@pytest_asyncio.fixture
async def route_client(route_context):
    async with AsyncClient(
        transport=ASGITransport(app=route_context.app),
        base_url="http://test",
        headers={"Authorization": "Bearer unit-test-token"},
    ) as client:
        yield client
