from collections.abc import Sequence

from app.modules.customers.domain.entities.customer import Customer
from app.modules.customers.domain.repositories.customer_repository import (
    CustomerCriteria,
    CustomerRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class ListCustomersUseCase:
    def __init__(self, customers: CustomerRepository) -> None:
        self.customers = customers

    async def execute(
        self, criteria: CustomerCriteria, actor: User
    ) -> tuple[Sequence[Customer], int]:
        return await self.customers.get_all(
            criteria, owner_id=customer_owner_scope(actor)
        )
