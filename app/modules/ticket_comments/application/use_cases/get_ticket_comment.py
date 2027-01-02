from uuid import UUID

from app.modules.ticket_comments.domain.entities.ticket_comment import TicketComment
from app.modules.ticket_comments.domain.exceptions import TicketCommentNotFound
from app.modules.ticket_comments.domain.repositories.ticket_comment_repository import (
    TicketCommentRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class GetTicketCommentUseCase:
    def __init__(self, comments: TicketCommentRepository) -> None:
        self.comments = comments

    async def execute(self, comment_id: UUID, actor: User) -> TicketComment:
        comment = await self.comments.get_by_id(
            comment_id, owner_id=customer_owner_scope(actor)
        )
        if comment is None:
            raise TicketCommentNotFound("Resource not found")
        return comment
