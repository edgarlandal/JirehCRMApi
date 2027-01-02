from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.interactions.domain.enums import InteractionChannel


@dataclass
class Interaction:
    id: UUID | None
    customer_id: UUID
    contact_id: UUID | None
    created_by_id: UUID
    channel: InteractionChannel
    summary: str
    occurred_at: datetime
    created_at: datetime | None
    updated_at: datetime | None
    # Solo de lectura: los calcula la persistencia a partir de los identificadores.
    customer_name: str | None = None
    contact_name: str | None = None
    created_by_name: str | None = None
