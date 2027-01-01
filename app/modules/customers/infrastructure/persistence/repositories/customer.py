from uuid import UUID

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.customers.domain.enums import CustomerStatus
from app.modules.customers.infrastructure.persistence.models.customer import Customer
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)


class CustomerRepository(CRMRepository[Customer]):
    search_fields = (
        "name",
        "tax_id",
    )

    def __init__(self, db: AsyncSession):
        super().__init__(Customer, db)

    def _apply_owner_scope(self, query: Select, owner_id: UUID) -> Select:
        return query.where(Customer.assigned_to_id == owner_id)

    async def archive(self, record: Customer) -> Customer:
        return await self.update(record, {"status": CustomerStatus.INACTIVE})
