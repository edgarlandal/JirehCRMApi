from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.users.domain.entities.user import UserRole


@dataclass(frozen=True)
class CreateUser:
    email: str
    password: str
    firstname: str
    lastname: str


@dataclass(frozen=True)
class UpdateUser:
    firstname: str | None = None
    lastname: str | None = None
    is_active: bool | None = None
    is_verified: bool | None = None
    role: UserRole | None = None


@dataclass(frozen=True)
class UserResult:
    id: UUID
    email: str
    firstname: str
    lastname: str
    role: UserRole
    is_active: bool
    is_verified: bool
    created_at: datetime
    last_login_at: datetime | None
