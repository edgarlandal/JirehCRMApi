"""Compatibility exports. The SQLAlchemy user model lives in the users module."""

from app.modules.users.infrastructure.persistence.models.user_model import (
    UserModel as User,
    UserRole,
)

__all__ = ["User", "UserRole"]
