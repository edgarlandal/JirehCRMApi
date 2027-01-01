from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.catalog.domain.repositories.service_repository import ServiceRepository
from app.modules.catalog.infrastructure.persistence.repositories.sqlalchemy_service_repository import (
    SQLAlchemyServiceRepository,
)


def get_service_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> ServiceRepository:
    return SQLAlchemyServiceRepository(db)
