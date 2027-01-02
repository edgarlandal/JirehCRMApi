from app.modules.tickets.domain.entities.ticket import Ticket
from app.modules.tickets.infrastructure.persistence.models.ticket import (
    Ticket as TicketModel,
)


def to_domain(model: TicketModel) -> Ticket:
    return Ticket(
        id=model.id,
        customer_id=model.customer_id,
        contact_id=model.contact_id,
        service_id=model.service_id,
        assigned_to_id=model.assigned_to_id,
        created_by_id=model.created_by_id,
        subject=model.subject,
        description=model.description,
        status=model.status,
        priority=model.priority,
        resolved_at=model.resolved_at,
        closed_at=model.closed_at,
        created_at=model.created_at,
        updated_at=model.updated_at,
        customer_name=model.customer_name,
        contact_name=model.contact_name,
        service_name=model.service_name,
        assigned_to_name=model.assigned_to_name,
        created_by_name=model.created_by_name,
    )


def to_new_model(ticket: Ticket) -> TicketModel:
    """El identificador y las fechas de registro los asigna el modelo."""
    return TicketModel(
        customer_id=ticket.customer_id,
        contact_id=ticket.contact_id,
        service_id=ticket.service_id,
        assigned_to_id=ticket.assigned_to_id,
        created_by_id=ticket.created_by_id,
        subject=ticket.subject,
        description=ticket.description,
        status=ticket.status,
        priority=ticket.priority,
        resolved_at=ticket.resolved_at,
        closed_at=ticket.closed_at,
    )
