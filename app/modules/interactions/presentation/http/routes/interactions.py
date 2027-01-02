from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.auth.presentation.http.dependencies import ActiveUser
from app.modules.interactions.application.dto.interaction import (
    CreateInteraction,
    InteractionChanges,
)
from app.modules.interactions.application.use_cases.create_interaction import (
    CreateInteractionUseCase,
)
from app.modules.interactions.application.use_cases.get_interaction import (
    GetInteractionUseCase,
)
from app.modules.interactions.application.use_cases.list_interactions import (
    ListInteractionsUseCase,
)
from app.modules.interactions.application.use_cases.update_interaction import (
    UpdateInteractionUseCase,
)
from app.modules.interactions.domain.repositories.interaction_repository import (
    InteractionCriteria,
    InteractionRepository,
)
from app.modules.interactions.presentation.http.dependencies import (
    get_interaction_repository,
)
from app.modules.interactions.presentation.http.schemas.interaction import (
    InteractionCreate,
    InteractionFilters,
    InteractionResponse,
    InteractionUpdate,
)
from app.schemas.pagination import PaginateResponse
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations

router = APIRouter(prefix="/interactions", tags=["Interaction"])
Interactions = Annotated[InteractionRepository, Depends(get_interaction_repository)]
Relations = Annotated[CRMRelations, Depends(get_crm_relations)]


@router.post(
    "", response_model=InteractionResponse, status_code=status.HTTP_201_CREATED
)
async def create_interaction(
    data: InteractionCreate,
    actor: ActiveUser,
    interactions: Interactions,
    relations: Relations,
):
    return await CreateInteractionUseCase(interactions, relations).execute(
        CreateInteraction(**data.model_dump()), actor
    )


@router.get("", response_model=PaginateResponse[InteractionResponse])
async def list_interactions(
    filters: Annotated[InteractionFilters, Query()],
    actor: ActiveUser,
    interactions: Interactions,
):
    records, total = await ListInteractionsUseCase(interactions).execute(
        InteractionCriteria(**filters.model_dump()), actor
    )
    return PaginateResponse[InteractionResponse](
        items=[InteractionResponse.model_validate(record) for record in records],
        total=total,
        limit=filters.limit,
        offset=filters.offset,
    )


@router.get("/{interaction_id}", response_model=InteractionResponse)
async def get_interaction(
    interaction_id: UUID, actor: ActiveUser, interactions: Interactions
):
    return await GetInteractionUseCase(interactions).execute(interaction_id, actor)


@router.patch("/{interaction_id}", response_model=InteractionResponse)
async def update_interaction(
    interaction_id: UUID,
    data: InteractionUpdate,
    actor: ActiveUser,
    interactions: Interactions,
    relations: Relations,
):
    return await UpdateInteractionUseCase(interactions, relations).execute(
        interaction_id,
        InteractionChanges(**data.changes()),
        actor,
        data.expected(),
    )
