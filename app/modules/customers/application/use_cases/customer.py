from uuid import UUID

from app.modules.customers.application.dto.customer import (
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
)
from app.modules.customers.domain.enums import CustomerStatus
from app.modules.customers.infrastructure.persistence.models.customer import Customer
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.shared.crm.application.ports.crm_store import CRMStore
from app.shared.crm.application.use_cases.crm_base import CRMService
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class CustomerService(CRMService[Customer]):
    response_schema = CustomerResponse

    def __init__(self, repo: CRMStore[Customer], relations: CRMRelations) -> None:
        super().__init__(repo)
        self.relations = relations

    async def create(self, data: CustomerCreate, actor: User) -> Customer:
        self.scope(actor)
        values = data.model_dump()
        if actor.role == UserRole.USER:
            values["assigned_to_id"] = actor.id
        await self.relations.validate_assignee(values["assigned_to_id"])
        return await self._create_record(Customer(**values, created_by_id=actor.id))

    async def update(
        self, record_id: UUID, data: CustomerUpdate, actor: User
    ) -> Customer:
        record = await self.get_by_id(record_id, actor)
        values = data.model_dump(exclude_unset=True)
        if "assigned_to_id" in values:
            self.require_admin(actor)
            await self.relations.validate_assignee(values["assigned_to_id"])
        return await self._update_record(record, values)

    async def archive(self, record_id: UUID, actor: User) -> Customer:
        return await self.update(
            record_id, CustomerUpdate(status=CustomerStatus.INACTIVE), actor
        )
