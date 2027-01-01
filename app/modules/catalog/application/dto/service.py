from dataclasses import dataclass
from typing import TypedDict


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateService:
    name: str
    description: str | None = None
    category: str | None = None
    is_active: bool = True


class ServiceChanges(TypedDict, total=False):
    """Solo los campos enviados: omitir conserva el valor y ``None`` lo borra."""

    name: str
    description: str | None
    category: str | None
    is_active: bool
