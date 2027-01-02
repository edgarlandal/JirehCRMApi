import uuid

from app.modules.auth.application.dto.session import SessionTokens
from app.modules.auth.application.ports.token_service import TokenService
from app.modules.auth.domain.entities.refresh_token import RefreshToken


def new_session(
    tokens: TokenService, email: str, hashed_password: str
) -> tuple[SessionTokens, RefreshToken]:
    """Prepara una sesión: los tokens del cliente y el registro por guardar."""
    family_id = str(uuid.uuid4())
    issued = tokens.issue(email, family_id, hashed_password)
    return issued.tokens, RefreshToken(
        id=None,  # Lo asigna el adaptador de persistencia.
        user_email=email,
        token_hash=issued.refresh_token_hash,
        family_id=family_id,
        expires_at=issued.expires_at,
    )
