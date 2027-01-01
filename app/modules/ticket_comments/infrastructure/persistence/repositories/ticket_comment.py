from uuid import UUID

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.customers.infrastructure.persistence.models.customer import Customer
from app.modules.ticket_comments.infrastructure.persistence.models.ticket_comment import (
    TicketComment,
)
from app.modules.tickets.infrastructure.persistence.models.ticket import Ticket
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)


class TicketCommentRepository(CRMRepository[TicketComment]):
    def __init__(self, db: AsyncSession):
        super().__init__(TicketComment, db)

    def _apply_owner_scope(self, query: Select, owner_id: UUID) -> Select:
        return (
            query.join(Ticket, TicketComment.ticket_id == Ticket.id)
            .join(Customer, Ticket.customer_id == Customer.id)
            .where(Customer.assigned_to_id == owner_id)
        )
