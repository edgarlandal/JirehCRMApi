from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.ticket_comments.application.use_cases.ticket_comment import (
    TicketCommentService,
)
from app.modules.ticket_comments.infrastructure.persistence.repositories.ticket_comment import (
    TicketCommentRepository,
)
from app.modules.tickets.application.use_cases.get_ticket import GetTicketUseCase
from app.modules.tickets.domain.repositories.ticket_repository import TicketRepository
from app.modules.tickets.presentation.http.dependencies import get_ticket_repository


def get_ticket_comment_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TicketCommentRepository:
    return TicketCommentRepository(db=db)


def get_ticket_comment_service(
    repo: Annotated[TicketCommentRepository, Depends(get_ticket_comment_repository)],
    tickets: Annotated[TicketRepository, Depends(get_ticket_repository)],
) -> TicketCommentService:
    return TicketCommentService(repo, GetTicketUseCase(tickets))
