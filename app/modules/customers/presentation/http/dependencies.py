from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.customers.domain.repositories.customer_repository import (
    CustomerRepository,
)
from app.modules.customers.infrastructure.persistence.repositories.sqlalchemy_customer_repository import (
    SQLAlchemyCustomerRepository,
)


def get_customer_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> CustomerRepository:
    return SQLAlchemyCustomerRepository(db)
