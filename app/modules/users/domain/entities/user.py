"""User domain entity, independent from SQLAlchemy and HTTP."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID


class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"


@dataclass
class User:
    id: UUID | None
    email: str
    hashed_password: str
    firstname: str
    lastname: str
    role: UserRole
    is_active: bool
    is_verified: bool
    created_at: datetime | None
    updated_at: datetime | None
    last_login_at: datetime | None = None
