from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.ticket_comments.domain.repositories.ticket_comment_repository import (
    TicketCommentRepository,
)
from app.modules.ticket_comments.infrastructure.persistence.repositories.sqlalchemy_ticket_comment_repository import (
    SQLAlchemyTicketCommentRepository,
)
from app.modules.tickets.application.use_cases.get_ticket import GetTicketUseCase
from app.modules.tickets.domain.repositories.ticket_repository import TicketRepository
from app.modules.tickets.presentation.http.dependencies import get_ticket_repository


def get_ticket_comment_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TicketCommentRepository:
    return SQLAlchemyTicketCommentRepository(db)


def get_ticket_access(
    tickets: Annotated[TicketRepository, Depends(get_ticket_repository)],
) -> GetTicketUseCase:
    return GetTicketUseCase(tickets)
