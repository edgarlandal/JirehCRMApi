from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class TicketComment:
    id: UUID | None
    ticket_id: UUID
    author_user_id: UUID
    body: str
    is_internal: bool
    created_at: datetime | None
    updated_at: datetime | None
    # Solo de lectura: lo calcula la persistencia a partir del identificador.
    author_name: str | None = None
