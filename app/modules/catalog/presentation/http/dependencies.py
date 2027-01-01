from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.catalog.application.use_cases.service_catalog import (
    ServiceCatalogService,
)
from app.modules.catalog.infrastructure.persistence.repositories.service import (
    ServiceRepository,
)


def get_service_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> ServiceRepository:
    return ServiceRepository(db=db)


def get_service_catalog_service(
    repo: Annotated[ServiceRepository, Depends(get_service_repository)],
) -> ServiceCatalogService:
    return ServiceCatalogService(repo)
