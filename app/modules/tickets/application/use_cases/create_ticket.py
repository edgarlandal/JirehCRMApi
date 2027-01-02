from app.modules.tickets.application.dto.ticket import CreateTicket
from app.modules.tickets.domain.entities.ticket import Ticket
from app.modules.tickets.domain.enums import TicketStatus
from app.modules.tickets.domain.repositories.ticket_repository import TicketRepository
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class CreateTicketUseCase:
    def __init__(self, tickets: TicketRepository, relations: CRMRelations) -> None:
        self.tickets = tickets
        self.relations = relations

    async def execute(self, data: CreateTicket, actor: User) -> Ticket:
        await self.relations.validate_links(
            {
                "customer_id": data.customer_id,
                "contact_id": data.contact_id,
                "service_id": data.service_id,
                "assigned_to_id": data.assigned_to_id,
            },
            actor,
        )
        return await self.tickets.create(
            Ticket(
                id=None,  # Lo asigna el adaptador de persistencia.
                customer_id=data.customer_id,
                contact_id=data.contact_id,
                service_id=data.service_id,
                assigned_to_id=data.assigned_to_id,
                created_by_id=actor.id,
                subject=data.subject,
                description=data.description,
                status=TicketStatus.OPEN,
                priority=data.priority,
                resolved_at=None,
                closed_at=None,
                created_at=None,
                updated_at=None,
            )
        )
