import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.modules.users.domain.enums import UserRole
from app.modules.users.domain.policies.email import normalize_email
from app.modules.users.presentation.http.validators import (
    MAX_PASSWORD_LENGTH,
    NewPassword,
)


class UserBase(BaseModel):
    email: EmailStr
    firstname: str
    lastname: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return normalize_email(v)

    @field_validator("firstname", "lastname")
    @classmethod
    def clean_names(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("The value can't empty")

        return cleaned


class UserCreate(UserBase):
    model_config = ConfigDict(extra="forbid")

    firstname: str = Field(max_length=255)
    lastname: str = Field(max_length=255)
    password: NewPassword


class UserProfileUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    firstname: str | None = Field(default=None, min_length=1, max_length=255)
    lastname: str | None = Field(default=None, min_length=1, max_length=255)

    @field_validator("firstname", "lastname", mode="before")
    @classmethod
    def reject_null(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("El valor no puede ser null.")
        return value


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Sin la política: una cuenta antigua podría no cumplirla.
    current_password: str = Field(max_length=MAX_PASSWORD_LENGTH)
    new_password: NewPassword


class UserAdminUpdate(UserProfileUpdate):
    is_active: bool | None = None
    is_verified: bool | None = None
    role: UserRole | None = None

    @field_validator("is_active", "is_verified", "role", mode="before")
    @classmethod
    def reject_admin_null(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("El valor no puede ser null.")
        return value


class UserReponse(UserBase):
    id: uuid.UUID
    role: UserRole
    is_active: bool
    is_verified: bool
    created_at: datetime
    last_login_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class AssignableUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
