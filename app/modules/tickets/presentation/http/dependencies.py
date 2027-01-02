from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.tickets.domain.repositories.ticket_repository import TicketRepository
from app.modules.tickets.infrastructure.persistence.repositories.sqlalchemy_ticket_repository import (
    SQLAlchemyTicketRepository,
)


def get_ticket_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TicketRepository:
    return SQLAlchemyTicketRepository(db)
