from datetime import UTC, datetime, timedelta

from app.core.config import settings
from app.modules.auth.application.dto.session import IssuedSession, SessionTokens
from app.modules.auth.application.ports.token_service import TokenService, TokenType
from app.modules.auth.infrastructure.security.tokens import (
    create_access_token,
    create_refresh_token,
    decode_acces_token,
    hash_token,
)


class JWTTokenService(TokenService):
    def issue(self, email: str, family_id: str) -> IssuedSession:
        refresh_token = create_refresh_token({"sub": email, "family_id": family_id})
        return IssuedSession(
            tokens=SessionTokens(
                access_token=create_access_token({"sub": email}),
                refresh_token=refresh_token,
            ),
            refresh_token_hash=hash_token(refresh_token),
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )

    def read_subject(self, token: str, expected_type: TokenType) -> str:
        return decode_acces_token(token, expected_type)["sub"]

    def hash(self, token: str) -> str:
        return hash_token(token)
