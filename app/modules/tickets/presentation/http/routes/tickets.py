from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.auth.presentation.http.dependencies import ActiveUser
from app.modules.tickets.application.dto.ticket import CreateTicket, TicketChanges
from app.modules.tickets.application.use_cases.create_ticket import CreateTicketUseCase
from app.modules.tickets.application.use_cases.get_ticket import GetTicketUseCase
from app.modules.tickets.application.use_cases.list_tickets import ListTicketsUseCase
from app.modules.tickets.application.use_cases.update_ticket import UpdateTicketUseCase
from app.modules.tickets.domain.repositories.ticket_repository import (
    TicketCriteria,
    TicketRepository,
)
from app.modules.tickets.presentation.http.dependencies import get_ticket_repository
from app.modules.tickets.presentation.http.schemas.ticket import (
    TicketCreate,
    TicketFilters,
    TicketResponse,
    TicketUpdate,
)
from app.schemas.pagination import PaginateResponse
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations

router = APIRouter(prefix="/tickets", tags=["Ticket"])
Tickets = Annotated[TicketRepository, Depends(get_ticket_repository)]
Relations = Annotated[CRMRelations, Depends(get_crm_relations)]


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    data: TicketCreate,
    actor: ActiveUser,
    tickets: Tickets,
    relations: Relations,
):
    return await CreateTicketUseCase(tickets, relations).execute(
        CreateTicket(**data.model_dump()), actor
    )


@router.get("", response_model=PaginateResponse[TicketResponse])
async def list_tickets(
    filters: Annotated[TicketFilters, Query()],
    actor: ActiveUser,
    tickets: Tickets,
):
    records, total = await ListTicketsUseCase(tickets).execute(
        TicketCriteria(**filters.model_dump()), actor
    )
    return PaginateResponse[TicketResponse](
        items=[TicketResponse.model_validate(record) for record in records],
        total=total,
        limit=filters.limit,
        offset=filters.offset,
    )


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: UUID, actor: ActiveUser, tickets: Tickets):
    return await GetTicketUseCase(tickets).execute(ticket_id, actor)


@router.patch("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: UUID,
    data: TicketUpdate,
    actor: ActiveUser,
    tickets: Tickets,
    relations: Relations,
):
    return await UpdateTicketUseCase(tickets, relations).execute(
        ticket_id, TicketChanges(**data.model_dump(exclude_unset=True)), actor
    )
