from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.auth.presentation.http.dependencies import ActiveUser
from app.modules.customers.application.dto.customer import (
    CreateCustomer,
    CustomerChanges,
)
from app.modules.customers.application.use_cases.archive_customer import (
    ArchiveCustomerUseCase,
)
from app.modules.customers.application.use_cases.create_customer import (
    CreateCustomerUseCase,
)
from app.modules.customers.application.use_cases.get_customer import GetCustomerUseCase
from app.modules.customers.application.use_cases.list_customers import (
    ListCustomersUseCase,
)
from app.modules.customers.application.use_cases.update_customer import (
    UpdateCustomerUseCase,
)
from app.modules.customers.domain.repositories.customer_repository import (
    CustomerCriteria,
    CustomerRepository,
)
from app.modules.customers.presentation.http.dependencies import get_customer_repository
from app.modules.customers.presentation.http.schemas.customer import (
    CustomerCreate,
    CustomerFilters,
    CustomerResponse,
    CustomerUpdate,
)
from app.schemas.pagination import PaginateResponse
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations

router = APIRouter(prefix="/customers", tags=["Customer"])
Customers = Annotated[CustomerRepository, Depends(get_customer_repository)]
Relations = Annotated[CRMRelations, Depends(get_crm_relations)]


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
async def create_customer(
    data: CustomerCreate,
    actor: ActiveUser,
    customers: Customers,
    relations: Relations,
):
    return await CreateCustomerUseCase(customers, relations).execute(
        CreateCustomer(**data.model_dump()), actor
    )


@router.get("", response_model=PaginateResponse[CustomerResponse])
async def list_customers(
    filters: Annotated[CustomerFilters, Query()],
    actor: ActiveUser,
    customers: Customers,
):
    records, total = await ListCustomersUseCase(customers).execute(
        CustomerCriteria(**filters.model_dump()), actor
    )
    return PaginateResponse[CustomerResponse](
        items=[CustomerResponse.model_validate(record) for record in records],
        total=total,
        limit=filters.limit,
        offset=filters.offset,
    )


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(customer_id: UUID, actor: ActiveUser, customers: Customers):
    return await GetCustomerUseCase(customers).execute(customer_id, actor)


@router.patch("/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: UUID,
    data: CustomerUpdate,
    actor: ActiveUser,
    customers: Customers,
    relations: Relations,
):
    return await UpdateCustomerUseCase(customers, relations).execute(
        customer_id, CustomerChanges(**data.model_dump(exclude_unset=True)), actor
    )


@router.post("/{customer_id}/archive", response_model=CustomerResponse)
async def archive_customer(
    customer_id: UUID,
    actor: ActiveUser,
    customers: Customers,
    relations: Relations,
):
    return await ArchiveCustomerUseCase(customers, relations).execute(
        customer_id, actor
    )
