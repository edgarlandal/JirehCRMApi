from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.interactions.domain.repositories.interaction_repository import (
    InteractionRepository,
)
from app.modules.interactions.infrastructure.persistence.repositories.sqlalchemy_interaction_repository import (
    SQLAlchemyInteractionRepository,
)


def get_interaction_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> InteractionRepository:
    return SQLAlchemyInteractionRepository(db)
