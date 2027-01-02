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
from app.modules.tickets.application.use_cases.get_ticket import GetTicketUseCase
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.shared.crm.application.ports.crm_store import CRMStore
from app.shared.crm.application.use_cases.crm_base import CRMService
from app.shared.crm.domain.exceptions import CRMAccessDenied, CRMRecordNotFound


class TicketCommentService(CRMService[TicketComment]):
    response_schema = TicketCommentResponse

    def __init__(
        self, repo: CRMStore[TicketComment], tickets: GetTicketUseCase
    ) -> None:
        super().__init__(repo)
        self.tickets = tickets

    async def get_all(self, filters: TicketCommentFilters, actor: User):
        if filters.ticket_id is not None:
            await self.tickets.execute(filters.ticket_id, actor)
        return await super().get_all(filters, actor)

    async def create(self, data: TicketCommentCreate, actor: User) -> TicketComment:
        await self.tickets.execute(data.ticket_id, actor)
        return await self._create_record(
            TicketComment(**data.model_dump(), author_user_id=actor.id)
        )

    async def update(
        self, record_id: UUID, data: TicketCommentUpdate, actor: User
    ) -> TicketComment:
        comment = await self.get_by_id(record_id, actor)
        if actor.role != UserRole.ADMIN and comment.author_user_id != actor.id:
            raise CRMAccessDenied("Only the author or an administrator can edit it")
        record = await self.repo.get_for_update(
            record_id, owner_id=self.scope(actor), expected=data.expected()
        )
        if record is None:
            raise CRMRecordNotFound("Resource not found")
        return await self._update_record(record, data.changes())
