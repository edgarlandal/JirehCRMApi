from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID

from app.modules.tickets.domain.enums import TicketPriority, TicketStatus


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateTicket:
    customer_id: UUID
    contact_id: UUID | None = None
    service_id: UUID | None = None
    assigned_to_id: UUID | None = None
    subject: str
    description: str
    priority: TicketPriority = TicketPriority.NORMAL


class TicketChanges(TypedDict, total=False):
    """Solo los campos enviados: omitir conserva el valor y ``None`` lo borra."""

    contact_id: UUID | None
    service_id: UUID | None
    assigned_to_id: UUID | None
    subject: str
    description: str
    status: TicketStatus
    priority: TicketPriority
