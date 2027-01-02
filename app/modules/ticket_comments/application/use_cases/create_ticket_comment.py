from app.modules.ticket_comments.application.dto.ticket_comment import (
    CreateTicketComment,
)
from app.modules.ticket_comments.domain.entities.ticket_comment import TicketComment
from app.modules.ticket_comments.domain.repositories.ticket_comment_repository import (
    TicketCommentRepository,
)
from app.modules.tickets.application.use_cases.get_ticket import GetTicketUseCase
from app.modules.users.domain.entities.user import User


class CreateTicketCommentUseCase:
    def __init__(
        self, comments: TicketCommentRepository, get_ticket: GetTicketUseCase
    ) -> None:
        self.comments = comments
        self.get_ticket = get_ticket

    async def execute(self, data: CreateTicketComment, actor: User) -> TicketComment:
        await self.get_ticket.execute(data.ticket_id, actor)
        return await self.comments.create(
            TicketComment(
                id=None,  # Lo asigna el adaptador de persistencia.
                ticket_id=data.ticket_id,
                author_user_id=actor.id,
                body=data.body,
                is_internal=data.is_internal,
                created_at=None,
                updated_at=None,
            )
        )
