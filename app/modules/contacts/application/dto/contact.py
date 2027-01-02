from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateContact:
    customer_id: UUID
    firstname: str
    lastname: str | None = None
    email: str | None = None
    phone: str | None = None
    position: str | None = None
    is_active: bool = True


class ContactChanges(TypedDict, total=False):
    """Solo los campos enviados: omitir conserva el valor y ``None`` lo borra."""

    firstname: str
    lastname: str | None
    email: str | None
    phone: str | None
    position: str | None
    is_active: bool
