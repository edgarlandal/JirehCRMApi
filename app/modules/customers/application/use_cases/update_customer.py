from uuid import UUID

from loguru import logger

from app.modules.customers.application.dto.customer import CustomerChanges
from app.modules.customers.application.use_cases.get_customer import GetCustomerUseCase
from app.modules.customers.domain.entities.customer import Customer
from app.modules.customers.domain.enums import CustomerStatus
from app.modules.customers.domain.exceptions import CustomerNotFound
from app.modules.customers.domain.repositories.customer_repository import (
    CustomerRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import (
    customer_owner_scope,
    require_administrator,
)
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class UpdateCustomerUseCase:
    def __init__(self, customers: CustomerRepository, relations: CRMRelations) -> None:
        self.customers = customers
        self.relations = relations

    async def execute(
        self, customer_id: UUID, changes: CustomerChanges, actor: User
    ) -> Customer:
        previous = await GetCustomerUseCase(self.customers).execute(customer_id, actor)
        if "assigned_to_id" in changes:
            require_administrator(actor)
            await self.relations.validate_assignee(changes["assigned_to_id"])
        updated = await self.customers.update(
            customer_id, changes, owner_id=customer_owner_scope(actor)
        )
        if updated is None:
            raise CustomerNotFound("Resource not found")
        self._log_sensitive_changes(previous, updated, actor)
        return updated

    @staticmethod
    def _log_sensitive_changes(
        previous: Customer, updated: Customer, actor: User
    ) -> None:
        if updated.assigned_to_id != previous.assigned_to_id:
            logger.info(
                "customer_reassigned",
                event="crm.customer_reassigned",
                actor_id=str(actor.id),
                customer_id=str(updated.id),
                previous_assigned_to_id=_as_text(previous.assigned_to_id),
                assigned_to_id=_as_text(updated.assigned_to_id),
            )
        if (
            updated.status != previous.status
            and updated.status == CustomerStatus.INACTIVE
        ):
            logger.info(
                "customer_archived",
                event="crm.customer_archived",
                actor_id=str(actor.id),
                customer_id=str(updated.id),
            )


def _as_text(user_id: UUID | None) -> str | None:
    """El log solo conserva tipos simples."""
    return str(user_id) if user_id is not None else None
