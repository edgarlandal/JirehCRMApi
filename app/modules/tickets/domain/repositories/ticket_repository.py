"""Contrato de persistencia de tickets."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.tickets.domain.entities.ticket import Ticket
from app.modules.tickets.domain.enums import TicketPriority, TicketStatus


@dataclass(frozen=True, slots=True, kw_only=True)
class TicketCriteria:
    """Filtros y página del listado; un filtro en ``None`` no se aplica."""

    customer_id: UUID | None = None
    contact_id: UUID | None = None
    service_id: UUID | None = None
    assigned_to_id: UUID | None = None
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    search: str | None = None
    created_from: datetime | None = None
    created_until: datetime | None = None
    limit: int = 20
    offset: int = 0


class TicketRepository(Protocol):
    """``owner_id`` limita a los clientes de un responsable; ``None`` no limita."""

    async def create(self, ticket: Ticket, /) -> Ticket: ...

    async def update(
        self,
        ticket_id: UUID,
        changes: Mapping[str, object],
        /,
        *,
        owner_id: UUID | None = None,
        expected: Mapping[str, object] | None = None,
    ) -> Ticket | None:
        """Rechaza el cambio si algún valor guardado ya no es el de ``expected``."""
        ...

    async def get_by_id(
        self, ticket_id: UUID, /, *, owner_id: UUID | None = None
    ) -> Ticket | None: ...

    async def get_all(
        self, criteria: TicketCriteria, /, *, owner_id: UUID | None = None
    ) -> tuple[Sequence[Ticket], int]: ...
