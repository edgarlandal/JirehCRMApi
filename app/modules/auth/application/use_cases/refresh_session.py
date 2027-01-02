from datetime import UTC, datetime
from typing import NoReturn

from loguru import logger

from app.modules.auth.application.dto.session import SessionTokens
from app.modules.auth.application.ports.token_service import TokenService
from app.modules.auth.domain.entities.refresh_token import RefreshToken
from app.modules.auth.domain.exceptions import SessionRejected
from app.modules.auth.domain.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)
from app.modules.users.domain.repositories.user_repository import UserRepository


class RefreshSessionUseCase:
    def __init__(
        self,
        users: UserRepository,
        sessions: RefreshTokenRepository,
        tokens: TokenService,
    ) -> None:
        self.users = users
        self.sessions = sessions
        self.tokens = tokens

    async def execute(self, refresh_token: str) -> SessionTokens:
        email = self.tokens.read_subject(refresh_token, "refresh")
        current = await self.sessions.get_by_hash(self.tokens.hash(refresh_token))
        if current is None:
            raise SessionRejected("Invalid or untrusted refresh token")
        if not current.is_redeemable:
            await self._reject_reuse(current.family_id)
        if current.is_expired(datetime.now(UTC)):
            raise SessionRejected("Refresh token expired")

        user = await self.users.get_by_email(email)
        if user is None or not user.is_active:
            raise SessionRejected("User not found or inactive")

        issued = self.tokens.issue(user.email, current.family_id, user.hashed_password)
        renewed = RefreshToken(
            id=None,  # Lo asigna el adaptador de persistencia.
            user_email=current.user_email,
            token_hash=issued.refresh_token_hash,
            family_id=current.family_id,
            expires_at=issued.expires_at,
        )
        # Otra petición pudo canjearlo después de leerlo.
        if not await self.sessions.rotate(current, renewed):
            await self._reject_reuse(current.family_id)
        logger.info(
            "refresh_succeeded", event="auth.refresh_succeeded", user_id=str(user.id)
        )
        return issued.tokens

    async def _reject_reuse(self, family_id: str) -> NoReturn:
        await self.sessions.revoke_family(family_id)
        logger.warning(
            "refresh_reuse", event="auth.refresh_reuse", reason="sessions_revoked"
        )
        raise SessionRejected(
            "Security alert: Refresh token reuse detected. All sessions revoked."
        )
