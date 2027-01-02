"""Persistence port for user use cases."""

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.users.domain.entities.user import User


class UserRepository(Protocol):
    async def create(self, user: User) -> User: ...

    async def update(self, user: User, values: dict[str, object]) -> User: ...

    async def record_login(
        self, user_id: UUID, verified_hash: str, at: datetime
    ) -> bool:
        """Anota el acceso; False si la contraseña verificada ya no es la vigente.

        No confirma: lo hace la transacción de quien llama.
        """
        ...

    async def replace_password(
        self, user_id: UUID, current_hash: str, new_hash: str
    ) -> bool:
        """Guarda el hash; False si `current_hash` ya no es el vigente.

        No confirma, y hasta entonces nadie puede abrir ni renovar sesiones del
        usuario.
        """
        ...

    async def delete(self, user: User) -> None: ...

    async def lock_active_admin_ids(self) -> set[UUID]:
        """Bloquea a los administradores activos hasta la siguiente escritura."""
        ...

    async def get_by_email(self, email: str) -> User | None: ...

    async def get_by_id(self, user_id: UUID) -> User | None: ...

    async def get_all(self, skip: int, limit: int) -> tuple[Sequence[User], int]: ...

    async def get_active(self, skip: int, limit: int) -> tuple[Sequence[User], int]: ...
