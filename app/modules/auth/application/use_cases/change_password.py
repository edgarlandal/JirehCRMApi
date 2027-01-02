import asyncio

from loguru import logger

from app.modules.auth.application.dto.session import SessionTokens
from app.modules.auth.application.helpers import new_session
from app.modules.auth.application.ports.token_service import TokenService
from app.modules.auth.application.ports.transaction import Transaction
from app.modules.auth.domain.exceptions import (
    IncorrectCurrentPassword,
    PasswordUnchanged,
)
from app.modules.auth.domain.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)
from app.modules.users.application.ports.password_hasher import PasswordHasher
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.repositories.user_repository import UserRepository


class ChangePasswordUseCase:
    def __init__(
        self,
        users: UserRepository,
        sessions: RefreshTokenRepository,
        password_hasher: PasswordHasher,
        tokens: TokenService,
        transaction: Transaction,
    ) -> None:
        self.users = users
        self.sessions = sessions
        self.password_hasher = password_hasher
        self.tokens = tokens
        self.transaction = transaction

    async def execute(
        self, user: User, current_password: str, new_password: str
    ) -> SessionTokens:
        """Cambia la contraseña, cierra todas las sesiones y abre una nueva."""
        verified_hash = user.hashed_password
        # Argon2 tarda decenas de milisegundos: fuera del bucle y de los bloqueos.
        if not await asyncio.to_thread(
            self.password_hasher.verify, current_password, verified_hash
        ):
            self._log_failure(user, "incorrect_current_password")
            raise IncorrectCurrentPassword("Current password is incorrect")
        if new_password == current_password:
            self._log_failure(user, "password_unchanged")
            raise PasswordUnchanged("New password must be different")
        new_hash = await asyncio.to_thread(self.password_hasher.hash, new_password)

        tokens, session = new_session(self.tokens, user.email, new_hash)
        async with self.transaction.begin():
            # Primero el usuario y después sus sesiones, como login y renovación.
            if not await self.users.replace_password(user.id, verified_hash, new_hash):
                self._log_failure(user, "concurrent_change")
                raise IncorrectCurrentPassword("Current password is incorrect")
            await self.sessions.revoke_all(user.email)
            await self.sessions.add(session)
        logger.info(
            "password_changed", event="auth.password_changed", user_id=str(user.id)
        )
        return tokens

    @staticmethod
    def _log_failure(user: User, reason: str) -> None:
        logger.warning(
            "password_change_failed",
            event="auth.password_change_failed",
            reason=reason,
            user_id=str(user.id),
        )
