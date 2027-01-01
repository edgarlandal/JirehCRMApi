from uuid import UUID

from app.modules.ticket_comments.application.dto.ticket_comment import (
    TicketCommentCreate,
    TicketCommentFilters,
    TicketCommentResponse,
    TicketCommentUpdate,
)
from app.modules.ticket_comments.infrastructure.persistence.models.ticket_comment import (
    TicketComment,
)
from app.modules.tickets.application.use_cases.ticket import TicketService
from app.modules.users.infrastructure.persistence.models.user_model import User
from app.shared.crm.application.ports.crm_store import CRMStore
from app.shared.crm.application.use_cases.crm_base import CRMService


class TicketCommentService(CRMService[TicketComment]):
    response_schema = TicketCommentResponse

    def __init__(self, repo: CRMStore[TicketComment], tickets: TicketService) -> None:
        super().__init__(repo)
        self.tickets = tickets

    async def get_all(self, filters: TicketCommentFilters, actor: User):
        if filters.ticket_id is not None:
            await self.tickets.get_by_id(filters.ticket_id, actor)
        return await super().get_all(filters, actor)

    async def create(self, data: TicketCommentCreate, actor: User) -> TicketComment:
        await self.tickets.get_by_id(data.ticket_id, actor)
        return await self._create_record(
            TicketComment(**data.model_dump(), author_user_id=actor.id)
        )

    async def update(
        self, record_id: UUID, data: TicketCommentUpdate, actor: User
    ) -> TicketComment:
        record = await self.get_by_id(record_id, actor)
        return await self._update_record(record, data.model_dump(exclude_unset=True))
