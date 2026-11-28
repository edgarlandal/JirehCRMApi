"""Compatibility facade for security helpers moved to their owning modules.

New code should import password operations from ``users.infrastructure`` and
token operations from ``auth.infrastructure``.
"""

# Keep these names available for existing internal scripts and integrations.
from datetime import datetime, timedelta, timezone  # noqa: F401
from typing import Any, Literal  # noqa: F401

from app.modules.auth.infrastructure.security.tokens import (
    create_access_token as create_access_token,
)
from app.modules.auth.infrastructure.security.tokens import (
    create_jwt_token as create_jwt_token,
)
from app.modules.auth.infrastructure.security.tokens import (
    create_refresh_token as create_refresh_token,
)
from app.modules.auth.infrastructure.security.tokens import (
    decode_acces_token as decode_acces_token,
)
from app.modules.auth.infrastructure.security.tokens import hash_token as hash_token
from app.modules.users.infrastructure.services.argon2_password_hasher import (
    hash_password as hash_password,
)
from app.modules.users.infrastructure.services.argon2_password_hasher import (
    verify_password as verify_password,
)

__all__ = [
    "create_access_token",
    "create_jwt_token",
    "create_refresh_token",
    "decode_acces_token",
    "hash_password",
    "hash_token",
    "verify_password",
]
