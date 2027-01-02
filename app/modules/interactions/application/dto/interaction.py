from dataclasses import dataclass
from datetime import datetime
from typing import TypedDict
from uuid import UUID

from app.modules.interactions.domain.enums import InteractionChannel


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateInteraction:
    customer_id: UUID
    contact_id: UUID | None = None
    channel: InteractionChannel
    summary: str
    occurred_at: datetime


class InteractionChanges(TypedDict, total=False):
    """Solo los campos enviados: omitir conserva el valor y ``None`` lo borra."""

    contact_id: UUID | None
    channel: InteractionChannel
    summary: str
    occurred_at: datetime
