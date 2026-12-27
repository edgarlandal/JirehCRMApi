"""Compatibility import; authentication use cases live in ``modules.auth``."""

from app.modules.auth.application.use_cases.authenticate import AuthService

__all__ = ["AuthService"]
