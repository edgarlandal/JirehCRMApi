from uuid import UUID

from app.modules.tickets.domain.entities.ticket import Ticket
from app.modules.tickets.domain.exceptions import TicketNotFound
from app.modules.tickets.domain.repositories.ticket_repository import TicketRepository
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class GetTicketUseCase:
    def __init__(self, tickets: TicketRepository) -> None:
        self.tickets = tickets

    async def execute(self, ticket_id: UUID, actor: User) -> Ticket:
        ticket = await self.tickets.get_by_id(
            ticket_id, owner_id=customer_owner_scope(actor)
        )
        if ticket is None:
            raise TicketNotFound("Resource not found")
        return ticket
