import uuid
from datetime import UTC, datetime

from loguru import logger

from app.modules.auth.application.dto.session import SessionTokens
from app.modules.auth.application.ports.token_service import TokenService
from app.modules.auth.application.ports.transaction import Transaction
from app.modules.auth.domain.entities.refresh_token import RefreshToken
from app.modules.auth.domain.exceptions import InactiveAccount, InvalidCredentials
from app.modules.auth.domain.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)
from app.modules.users.application.ports.password_hasher import PasswordHasher
from app.modules.users.domain.policies.email import normalize_email
from app.modules.users.domain.repositories.user_repository import UserRepository


class LoginUseCase:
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

    async def execute(self, email: str, password: str) -> SessionTokens:
        user = await self.users.get_by_email(normalize_email(email))
        # Se verifica aunque no haya cuenta: el tiempo no debe revelar si existe.
        is_valid = self.password_hasher.verify(
            password, user.hashed_password if user else None
        )
        if user is None or not is_valid:
            logger.warning(
                "Authentication attempt failed: Invalid credentials",
                event="auth.login_failed",
                reason="invalid_credentials",
            )
            raise InvalidCredentials("Invalids Credentials")
        if not user.is_active:
            logger.warning(
                "login_failed", event="auth.login_failed", reason="inactive_account"
            )
            raise InactiveAccount("Inactive user account")

        family_id = str(uuid.uuid4())
        issued = self.tokens.issue(user.email, family_id)
        session = RefreshToken(
            id=None,  # Lo asigna el adaptador de persistencia.
            user_email=user.email,
            token_hash=issued.refresh_token_hash,
            family_id=family_id,
            expires_at=issued.expires_at,
        )
        async with self.transaction.begin():
            await self.users.record_login(user.id, datetime.now(UTC))
            await self.sessions.add(session)
        logger.info(
            "login_succeeded", event="auth.login_succeeded", user_id=str(user.id)
        )
        return issued.tokens
