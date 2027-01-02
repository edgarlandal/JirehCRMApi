"""Estados por los que puede pasar un ticket y fechas que fija cada cambio."""

from collections.abc import Mapping
from datetime import datetime

from app.modules.tickets.domain.enums import TicketStatus
from app.modules.tickets.domain.exceptions import InvalidTicketTransition

TICKET_TRANSITIONS: Mapping[TicketStatus, frozenset[TicketStatus]] = {
    TicketStatus.OPEN: frozenset(
        {
            TicketStatus.IN_PROGRESS,
            TicketStatus.WAITING_CUSTOMER,
            TicketStatus.RESOLVED,
        }
    ),
    TicketStatus.IN_PROGRESS: frozenset(
        {TicketStatus.WAITING_CUSTOMER, TicketStatus.RESOLVED}
    ),
    TicketStatus.WAITING_CUSTOMER: frozenset(
        {TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED}
    ),
    TicketStatus.RESOLVED: frozenset({TicketStatus.CLOSED, TicketStatus.OPEN}),
    TicketStatus.CLOSED: frozenset({TicketStatus.OPEN}),
}


def transition_dates(
    current: TicketStatus, target: TicketStatus, now: datetime
) -> dict[str, datetime | None]:
    """Fechas que cambian al pasar a ``target``; repetir el estado no cambia nada."""
    if target == current:
        return {}
    if target not in TICKET_TRANSITIONS[current]:
        raise InvalidTicketTransition(
            f"Cannot transition from {current.value} to {target.value}"
        )
    if target == TicketStatus.RESOLVED:
        return {"resolved_at": now, "closed_at": None}
    if target == TicketStatus.CLOSED:
        return {"closed_at": now}
    return {"resolved_at": None, "closed_at": None}
