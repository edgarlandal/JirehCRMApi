from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.catalog.infrastructure.persistence.repositories.sqlalchemy_service_repository import (
    SQLAlchemyServiceRepository,
)
from app.modules.contacts.infrastructure.persistence.repositories.sqlalchemy_contact_repository import (
    SQLAlchemyContactRepository,
)
from app.modules.customers.infrastructure.persistence.repositories.sqlalchemy_customer_repository import (
    SQLAlchemyCustomerRepository,
)
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_user_repository import (
    SQLAlchemyUserRepository,
)
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


def get_crm_relations(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> CRMRelations:
    return CRMRelations(
        customers=SQLAlchemyCustomerRepository(db),
        contacts=SQLAlchemyContactRepository(db),
        users=SQLAlchemyUserRepository(db),
        catalog=SQLAlchemyServiceRepository(db),
    )
