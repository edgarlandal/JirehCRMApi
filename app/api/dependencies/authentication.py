"""Backward-compatible exports for authentication HTTP dependencies."""

from app.modules.auth.presentation.http.dependencies import (
    ActiveUser as ActiveUser,
)
from app.modules.auth.presentation.http.dependencies import (
    RoleChecker as RoleChecker,
)
from app.modules.auth.presentation.http.dependencies import (
    get_current_active_user as get_current_active_user,
)
from app.modules.auth.presentation.http.dependencies import (
    get_current_user as get_current_user,
)
from app.modules.auth.presentation.http.dependencies import (
    oauth_scheme as oauth_scheme,
)
from app.modules.auth.presentation.http.dependencies import (
    require_role as require_role,
)

__all__ = [
    "ActiveUser",
    "RoleChecker",
    "get_current_active_user",
    "get_current_user",
    "oauth_scheme",
    "require_role",
]
