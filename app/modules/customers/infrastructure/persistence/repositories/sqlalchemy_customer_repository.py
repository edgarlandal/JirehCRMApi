from uuid import UUID

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.customers.domain.entities.customer import Customer
from app.modules.customers.infrastructure.persistence.mappers.customer_mapper import (
    to_domain,
    to_new_model,
)
from app.modules.customers.infrastructure.persistence.models.customer import (
    Customer as CustomerModel,
)
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)
from app.shared.crm.infrastructure.persistence.repositories.mapped_crm_repository import (
    MappedCRMRepository,
)


class _CustomerRecords(CRMRepository[CustomerModel]):
    search_fields = ("name", "tax_id")

    def _apply_owner_scope(self, query: Select, owner_id: UUID) -> Select:
        return query.where(CustomerModel.assigned_to_id == owner_id)


class SQLAlchemyCustomerRepository(MappedCRMRepository[Customer, CustomerModel]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(_CustomerRecords(CustomerModel, db), to_domain, to_new_model)
