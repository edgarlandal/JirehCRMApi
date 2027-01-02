from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.tickets.domain.enums import TicketPriority, TicketStatus


@dataclass
class Ticket:
    id: UUID | None
    customer_id: UUID
    contact_id: UUID | None
    service_id: UUID | None
    assigned_to_id: UUID | None
    created_by_id: UUID
    subject: str
    description: str
    status: TicketStatus
    priority: TicketPriority
    resolved_at: datetime | None
    closed_at: datetime | None
    created_at: datetime | None
    updated_at: datetime | None
    # Solo de lectura: los calcula la persistencia a partir de los identificadores.
    customer_name: str | None = None
    contact_name: str | None = None
    service_name: str | None = None
    assigned_to_name: str | None = None
    created_by_name: str | None = None
