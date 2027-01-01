from uuid import UUID

from app.modules.customers.application.dto.customer import CustomerChanges
from app.modules.customers.application.use_cases.update_customer import (
    UpdateCustomerUseCase,
)
from app.modules.customers.domain.entities.customer import Customer
from app.modules.customers.domain.enums import CustomerStatus
from app.modules.customers.domain.repositories.customer_repository import (
    CustomerRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class ArchiveCustomerUseCase:
    def __init__(self, customers: CustomerRepository, relations: CRMRelations) -> None:
        self.customers = customers
        self.relations = relations

    async def execute(self, customer_id: UUID, actor: User) -> Customer:
        return await UpdateCustomerUseCase(self.customers, self.relations).execute(
            customer_id, CustomerChanges(status=CustomerStatus.INACTIVE), actor
        )
