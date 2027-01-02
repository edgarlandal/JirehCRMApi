from dataclasses import dataclass
from datetime import datetime


@dataclass
class RefreshToken:
    """Una renovación de la sesión; del token solo se conserva su hash."""

    id: str | None
    user_email: str
    token_hash: str
    family_id: str
    expires_at: datetime
    revoked: bool = False
    used_at: datetime | None = None

    @property
    def is_redeemable(self) -> bool:
        return self.used_at is None and not self.revoked

    def is_expired(self, now: datetime) -> bool:
        return self.expires_at < now
