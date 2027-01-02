"""Contrato de persistencia de las sesiones."""

from typing import Protocol

from app.modules.auth.domain.entities.refresh_token import RefreshToken


class RefreshTokenRepository(Protocol):
    async def add(self, token: RefreshToken, /) -> None:
        """Añade la sesión sin confirmar: lo hace la transacción de quien llama."""
        ...

    async def get_by_hash(self, token_hash: str, /) -> RefreshToken | None: ...

    async def rotate(self, current: RefreshToken, new: RefreshToken, /) -> bool:
        """Canjea el token por otro en una transacción; False si ya no es canjeable."""
        ...

    async def revoke(self, token_hash: str, /) -> None: ...

    async def revoke_all(self, user_email: str, /) -> None:
        """Revoca las sesiones del usuario sin confirmar: lo hace quien llama.

        Exige tener bloqueado al usuario, para que no aparezcan otras entretanto.
        """
        ...

    async def revoke_family(self, family_id: str, /) -> None: ...
