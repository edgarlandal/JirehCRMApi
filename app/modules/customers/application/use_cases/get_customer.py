from uuid import UUID

from app.modules.customers.domain.entities.customer import Customer
from app.modules.customers.domain.exceptions import CustomerNotFound
from app.modules.customers.domain.repositories.customer_repository import (
    CustomerRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class GetCustomerUseCase:
    def __init__(self, customers: CustomerRepository) -> None:
        self.customers = customers

    async def execute(self, customer_id: UUID, actor: User) -> Customer:
        customer = await self.customers.get_by_id(
            customer_id, owner_id=customer_owner_scope(actor)
        )
        if customer is None:
            raise CustomerNotFound("Resource not found")
        return customer
