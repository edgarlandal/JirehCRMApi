from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionTokens:
    """Lo que recibe el cliente."""

    access_token: str
    refresh_token: str


@dataclass(frozen=True, slots=True, kw_only=True)
class IssuedSession:
    """Los tokens y lo que se guarda para poder renovarlos."""

    tokens: SessionTokens
    refresh_token_hash: str
    expires_at: datetime
