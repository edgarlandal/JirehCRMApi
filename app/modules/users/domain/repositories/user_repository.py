"""Persistence port for user use cases."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from app.modules.users.domain.entities.user import User


class UserRepository(Protocol):
    async def create(self, user: User) -> User: ...

    async def update(self, user: User, values: dict[str, object]) -> User: ...

    async def delete(self, user: User) -> None: ...

    async def lock_active_admin_ids(self) -> set[UUID]:
        """Bloquea a los administradores activos hasta la siguiente escritura."""
        ...

    async def get_by_email(self, email: str) -> User | None: ...

    async def get_by_id(self, user_id: UUID) -> User | None: ...

    async def get_all(self, skip: int, limit: int) -> tuple[Sequence[User], int]: ...

    async def get_active(self, skip: int, limit: int) -> tuple[Sequence[User], int]: ...
