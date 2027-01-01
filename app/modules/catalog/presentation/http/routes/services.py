from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.auth.presentation.http.dependencies import ActiveUser
from app.modules.catalog.application.dto.service import CreateService, ServiceChanges
from app.modules.catalog.application.use_cases.create_service import (
    CreateServiceUseCase,
)
from app.modules.catalog.application.use_cases.deactivate_service import (
    DeactivateServiceUseCase,
)
from app.modules.catalog.application.use_cases.get_service import GetServiceUseCase
from app.modules.catalog.application.use_cases.list_services import ListServicesUseCase
from app.modules.catalog.application.use_cases.update_service import (
    UpdateServiceUseCase,
)
from app.modules.catalog.domain.repositories.service_repository import (
    ServiceCriteria,
    ServiceRepository,
)
from app.modules.catalog.presentation.http.dependencies import get_service_repository
from app.modules.catalog.presentation.http.schemas.service import (
    ServiceCreate,
    ServiceFilters,
    ServiceResponse,
    ServiceUpdate,
)
from app.schemas.pagination import PaginateResponse

router = APIRouter(prefix="/services", tags=["Service catalog"])
Services = Annotated[ServiceRepository, Depends(get_service_repository)]


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
async def create_service(data: ServiceCreate, actor: ActiveUser, services: Services):
    return await CreateServiceUseCase(services).execute(
        CreateService(**data.model_dump()), actor
    )


@router.get("", response_model=PaginateResponse[ServiceResponse])
async def list_services(
    filters: Annotated[ServiceFilters, Query()],
    actor: ActiveUser,
    services: Services,
):
    records, total = await ListServicesUseCase(services).execute(
        ServiceCriteria(**filters.model_dump()), actor
    )
    return PaginateResponse[ServiceResponse](
        items=[ServiceResponse.model_validate(record) for record in records],
        total=total,
        limit=filters.limit,
        offset=filters.offset,
    )


@router.get("/{service_id}", response_model=ServiceResponse)
async def get_service(service_id: UUID, actor: ActiveUser, services: Services):
    return await GetServiceUseCase(services).execute(service_id, actor)


@router.patch("/{service_id}", response_model=ServiceResponse)
async def update_service(
    service_id: UUID,
    data: ServiceUpdate,
    actor: ActiveUser,
    services: Services,
):
    return await UpdateServiceUseCase(services).execute(
        service_id, ServiceChanges(**data.model_dump(exclude_unset=True)), actor
    )


@router.post("/{service_id}/deactivate", response_model=ServiceResponse)
async def deactivate_service(service_id: UUID, actor: ActiveUser, services: Services):
    return await DeactivateServiceUseCase(services).execute(service_id, actor)
