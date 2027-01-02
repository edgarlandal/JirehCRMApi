from loguru import logger

from app.modules.auth.application.ports.token_service import TokenService
from app.modules.auth.domain.exceptions import UnknownSession
from app.modules.auth.domain.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)


class LogoutUseCase:
    def __init__(self, sessions: RefreshTokenRepository, tokens: TokenService) -> None:
        self.sessions = sessions
        self.tokens = tokens

    async def execute(self, refresh_token: str) -> None:
        token_hash = self.tokens.hash(refresh_token)
        session = await self.sessions.get_by_hash(token_hash)
        if session is None:
            raise UnknownSession("Invalid or expired refresh token")
        if session.revoked:
            return
        await self.sessions.revoke(token_hash)
        logger.info("logout_succeeded", event="auth.logout_succeeded")
