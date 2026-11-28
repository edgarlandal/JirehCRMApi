"""Compatibility import; authentication routes live in ``modules.auth``."""

from app.modules.auth.presentation.http.routes.auth import router

__all__ = ["router"]
