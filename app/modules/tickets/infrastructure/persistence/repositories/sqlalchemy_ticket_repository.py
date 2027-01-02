from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tickets.domain.entities.ticket import Ticket
from app.modules.tickets.infrastructure.persistence.mappers.ticket_mapper import (
    to_domain,
    to_new_model,
)
from app.modules.tickets.infrastructure.persistence.models.ticket import (
    Ticket as TicketModel,
)
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)
from app.shared.crm.infrastructure.persistence.repositories.mapped_crm_repository import (
    MappedCRMRepository,
)


class _TicketRecords(CRMRepository[TicketModel]):
    search_fields = ("subject",)


class SQLAlchemyTicketRepository(MappedCRMRepository[Ticket, TicketModel]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(_TicketRecords(TicketModel, db), to_domain, to_new_model)
