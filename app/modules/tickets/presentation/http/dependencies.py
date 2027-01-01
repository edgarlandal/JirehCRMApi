from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.tickets.application.use_cases.ticket import TicketService
from app.modules.tickets.infrastructure.persistence.repositories.ticket import (
    TicketRepository,
)
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations


def get_ticket_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TicketRepository:
    return TicketRepository(db=db)


def get_ticket_service(
    repo: Annotated[TicketRepository, Depends(get_ticket_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> TicketService:
    return TicketService(repo, relations)
