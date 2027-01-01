from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.interactions.application.use_cases.interaction import (
    InteractionService,
)
from app.modules.interactions.infrastructure.persistence.repositories.interaction import (
    InteractionRepository,
)
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations


def get_interaction_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> InteractionRepository:
    return InteractionRepository(db=db)


def get_interaction_service(
    repo: Annotated[InteractionRepository, Depends(get_interaction_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> InteractionService:
    return InteractionService(repo, relations)
