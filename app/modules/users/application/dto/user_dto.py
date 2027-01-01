from dataclasses import dataclass
from uuid import UUID

from app.modules.users.domain.enums import UserRole


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateUser:
    email: str
    password: str
    firstname: str
    lastname: str


@dataclass(frozen=True, slots=True, kw_only=True)
class UpdateUser:
    firstname: str | None = None
    lastname: str | None = None
    is_active: bool | None = None
    is_verified: bool | None = None
    role: UserRole | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class AssignableUser:
    id: UUID
    name: str
