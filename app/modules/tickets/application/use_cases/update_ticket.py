from collections.abc import Mapping
from datetime import UTC, datetime
from uuid import UUID

from app.modules.tickets.application.dto.ticket import TicketChanges
from app.modules.tickets.application.use_cases.get_ticket import GetTicketUseCase
from app.modules.tickets.domain.entities.ticket import Ticket
from app.modules.tickets.domain.exceptions import TicketNotFound
from app.modules.tickets.domain.policies.transitions import transition_dates
from app.modules.tickets.domain.repositories.ticket_repository import TicketRepository
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.reassignment_log import log_reassignment
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.domain.policies.unmodified import ensure_unmodified


class UpdateTicketUseCase:
    def __init__(self, tickets: TicketRepository, relations: CRMRelations) -> None:
        self.tickets = tickets
        self.relations = relations

    async def execute(
        self,
        ticket_id: UUID,
        changes: TicketChanges,
        actor: User,
        expected: Mapping[str, object] | None = None,
    ) -> Ticket:
        previous = await GetTicketUseCase(self.tickets).execute(ticket_id, actor)
        ensure_unmodified(previous, expected)
        await self.relations.validate_links(changes, actor, previous)
        target = changes.get("status", previous.status)
        dates = transition_dates(previous.status, target, datetime.now(UTC))
        # La transición solo es válida si el estado sigue siendo el que se leyó.
        if "status" in changes:
            expected = {**(expected or {}), "status": previous.status}
        updated = await self.tickets.update(
            ticket_id,
            {**changes, **dates},
            owner_id=customer_owner_scope(actor),
            expected=expected,
        )
        if updated is None:
            raise TicketNotFound("Resource not found")
        log_reassignment(
            "ticket",
            updated.id,
            previous_id=previous.assigned_to_id,
            current_id=updated.assigned_to_id,
            actor=actor,
        )
        return updated
