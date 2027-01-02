from collections.abc import Sequence

from app.modules.ticket_comments.domain.entities.ticket_comment import TicketComment
from app.modules.ticket_comments.domain.repositories.ticket_comment_repository import (
    TicketCommentCriteria,
    TicketCommentRepository,
)
from app.modules.tickets.application.use_cases.get_ticket import GetTicketUseCase
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class ListTicketCommentsUseCase:
    def __init__(
        self, comments: TicketCommentRepository, get_ticket: GetTicketUseCase
    ) -> None:
        self.comments = comments
        self.get_ticket = get_ticket

    async def execute(
        self, criteria: TicketCommentCriteria, actor: User
    ) -> tuple[Sequence[TicketComment], int]:
        # Un ticket sin acceso responde 404, no una lista vacía.
        if criteria.ticket_id is not None:
            await self.get_ticket.execute(criteria.ticket_id, actor)
        return await self.comments.get_all(
            criteria, owner_id=customer_owner_scope(actor)
        )
