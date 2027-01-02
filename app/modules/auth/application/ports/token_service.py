from typing import Literal, Protocol

from app.modules.auth.application.dto.session import IssuedSession

type TokenType = Literal["access", "refresh"]


class TokenService(Protocol):
    def issue(self, email: str, family_id: str) -> IssuedSession: ...

    def read_subject(self, token: str, expected_type: TokenType) -> str:
        """Devuelve el correo, o lanza ``InvalidToken``."""
        ...

    def hash(self, token: str) -> str: ...
