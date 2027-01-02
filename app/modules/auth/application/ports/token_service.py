from typing import Literal, Protocol

from app.modules.auth.application.dto.session import IssuedSession

type TokenType = Literal["access", "refresh"]


class TokenService(Protocol):
    def issue(self, email: str, family_id: str, hashed_password: str) -> IssuedSession:
        """Liga el token de acceso a la contraseña vigente."""
        ...

    def read_subject(self, token: str, expected_type: TokenType) -> str:
        """Devuelve el correo, o lanza ``InvalidToken``."""
        ...

    def matches_password(self, token: str, hashed_password: str) -> bool:
        """False si la contraseña cambió después de emitir el token de acceso."""
        ...

    def hash(self, token: str) -> str: ...
