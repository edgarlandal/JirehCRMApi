from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.auth.presentation.http.dependencies import ActiveUser
from app.modules.ticket_comments.application.dto.ticket_comment import (
    CreateTicketComment,
    TicketCommentChanges,
)
from app.modules.ticket_comments.application.use_cases.create_ticket_comment import (
    CreateTicketCommentUseCase,
)
from app.modules.ticket_comments.application.use_cases.get_ticket_comment import (
    GetTicketCommentUseCase,
)
from app.modules.ticket_comments.application.use_cases.list_ticket_comments import (
    ListTicketCommentsUseCase,
)
from app.modules.ticket_comments.application.use_cases.update_ticket_comment import (
    UpdateTicketCommentUseCase,
)
from app.modules.ticket_comments.domain.repositories.ticket_comment_repository import (
    TicketCommentCriteria,
    TicketCommentRepository,
)
from app.modules.ticket_comments.presentation.http.dependencies import (
    get_ticket_access,
    get_ticket_comment_repository,
)
from app.modules.ticket_comments.presentation.http.schemas.ticket_comment import (
    TicketCommentCreate,
    TicketCommentFilters,
    TicketCommentResponse,
    TicketCommentUpdate,
)
from app.modules.tickets.application.use_cases.get_ticket import GetTicketUseCase
from app.schemas.pagination import PaginateResponse

router = APIRouter(prefix="/ticket-comments", tags=["TicketComment"])
Comments = Annotated[TicketCommentRepository, Depends(get_ticket_comment_repository)]
TicketAccess = Annotated[GetTicketUseCase, Depends(get_ticket_access)]


@router.post(
    "", response_model=TicketCommentResponse, status_code=status.HTTP_201_CREATED
)
async def create_ticket_comment(
    data: TicketCommentCreate,
    actor: ActiveUser,
    comments: Comments,
    get_ticket: TicketAccess,
):
    return await CreateTicketCommentUseCase(comments, get_ticket).execute(
        CreateTicketComment(**data.model_dump()), actor
    )


@router.get("", response_model=PaginateResponse[TicketCommentResponse])
async def list_ticket_comments(
    filters: Annotated[TicketCommentFilters, Query()],
    actor: ActiveUser,
    comments: Comments,
    get_ticket: TicketAccess,
):
    records, total = await ListTicketCommentsUseCase(comments, get_ticket).execute(
        TicketCommentCriteria(**filters.model_dump()), actor
    )
    return PaginateResponse[TicketCommentResponse](
        items=[TicketCommentResponse.model_validate(record) for record in records],
        total=total,
        limit=filters.limit,
        offset=filters.offset,
    )


@router.get("/{comment_id}", response_model=TicketCommentResponse)
async def get_ticket_comment(comment_id: UUID, actor: ActiveUser, comments: Comments):
    return await GetTicketCommentUseCase(comments).execute(comment_id, actor)


@router.patch("/{comment_id}", response_model=TicketCommentResponse)
async def update_ticket_comment(
    comment_id: UUID,
    data: TicketCommentUpdate,
    actor: ActiveUser,
    comments: Comments,
):
    return await UpdateTicketCommentUseCase(comments).execute(
        comment_id, TicketCommentChanges(**data.changes()), actor, data.expected()
    )
