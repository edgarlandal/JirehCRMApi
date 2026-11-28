"""Compatibility import; refresh token persistence belongs to ``modules.auth``."""

from app.modules.auth.infrastructure.persistence.models.refresh_token_model import (
    RefreshToken,
)

__all__ = ["RefreshToken"]
