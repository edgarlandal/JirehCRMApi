from uuid import UUID

from sqlalchemy import Select

from app.modules.customers.infrastructure.persistence.models.customer import Customer
from app.modules.ticket_comments.infrastructure.persistence.models.ticket_comment import (
    TicketComment,
)
from app.modules.tickets.infrastructure.persistence.models.ticket import Ticket


def limit_to_owner(query: Select, owner_id: UUID) -> Select:
    """Un comentario pertenece al responsable del cliente de su ticket."""
    return (
        query.join(Ticket, TicketComment.ticket_id == Ticket.id)
        .join(Customer, Ticket.customer_id == Customer.id)
        .where(Customer.assigned_to_id == owner_id)
    )
