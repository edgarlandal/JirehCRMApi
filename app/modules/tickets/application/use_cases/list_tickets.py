from collections.abc import Sequence

from app.modules.tickets.domain.entities.ticket import Ticket
from app.modules.tickets.domain.repositories.ticket_repository import (
    TicketCriteria,
    TicketRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class ListTicketsUseCase:
    def __init__(self, tickets: TicketRepository) -> None:
        self.tickets = tickets

    async def execute(
        self, criteria: TicketCriteria, actor: User
    ) -> tuple[Sequence[Ticket], int]:
        return await self.tickets.get_all(
            criteria, owner_id=customer_owner_scope(actor)
        )
