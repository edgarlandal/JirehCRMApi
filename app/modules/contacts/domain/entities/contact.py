from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Contact:
    id: UUID | None
    customer_id: UUID
    firstname: str
    lastname: str | None
    email: str | None
    phone: str | None
    position: str | None
    is_active: bool
    created_at: datetime | None
    updated_at: datetime | None
    # Solo de lectura: lo calcula la persistencia a partir de customer_id.
    customer_name: str | None = None
