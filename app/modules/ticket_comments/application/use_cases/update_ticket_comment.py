from collections.abc import Mapping
from uuid import UUID

from app.modules.ticket_comments.application.dto.ticket_comment import (
    TicketCommentChanges,
)
from app.modules.ticket_comments.application.use_cases.get_ticket_comment import (
    GetTicketCommentUseCase,
)
from app.modules.ticket_comments.domain.entities.ticket_comment import TicketComment
from app.modules.ticket_comments.domain.exceptions import (
    TicketCommentEditDenied,
    TicketCommentNotFound,
)
from app.modules.ticket_comments.domain.repositories.ticket_comment_repository import (
    TicketCommentRepository,
)
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class UpdateTicketCommentUseCase:
    def __init__(self, comments: TicketCommentRepository) -> None:
        self.comments = comments

    async def execute(
        self,
        comment_id: UUID,
        changes: TicketCommentChanges,
        actor: User,
        expected: Mapping[str, object] | None = None,
    ) -> TicketComment:
        comment = await GetTicketCommentUseCase(self.comments).execute(
            comment_id, actor
        )
        if actor.role != UserRole.ADMIN and comment.author_user_id != actor.id:
            raise TicketCommentEditDenied(
                "Only the author or an administrator can edit it"
            )
        updated = await self.comments.update(
            comment_id,
            changes,
            owner_id=customer_owner_scope(actor),
            expected=expected,
        )
        if updated is None:
            raise TicketCommentNotFound("Resource not found")
        return updated
