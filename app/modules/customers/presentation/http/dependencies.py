from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.customers.application.use_cases.customer import CustomerService
from app.modules.customers.infrastructure.persistence.repositories.customer import (
    CustomerRepository,
)
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations


def get_customer_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> CustomerRepository:
    return CustomerRepository(db=db)


def get_customer_service(
    repo: Annotated[CustomerRepository, Depends(get_customer_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> CustomerService:
    return CustomerService(repo, relations)
