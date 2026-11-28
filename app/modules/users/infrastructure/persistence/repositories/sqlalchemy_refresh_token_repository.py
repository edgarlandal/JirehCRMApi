"""Compatibility import; refresh token persistence belongs to ``modules.auth``."""

from app.modules.auth.infrastructure.persistence.repositories.sqlalchemy_refresh_token_repository import (
    RefreshTokenRepository,
)

__all__ = ["RefreshTokenRepository"]
