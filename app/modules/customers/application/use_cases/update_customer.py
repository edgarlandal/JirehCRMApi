from collections.abc import Mapping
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
from app.shared.crm.application.reassignment_log import log_reassignment
from app.shared.crm.application.use_cases.crm_access import (
    customer_owner_scope,
    require_administrator,
)
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.domain.policies.unmodified import ensure_unmodified


class UpdateCustomerUseCase:
    def __init__(self, customers: CustomerRepository, relations: CRMRelations) -> None:
        self.customers = customers
        self.relations = relations

    async def execute(
        self,
        customer_id: UUID,
        changes: CustomerChanges,
        actor: User,
        expected: Mapping[str, object] | None = None,
    ) -> Customer:
        previous = await GetCustomerUseCase(self.customers).execute(customer_id, actor)
        if "assigned_to_id" in changes:
            require_administrator(actor)
        ensure_unmodified(previous, expected)
        if "assigned_to_id" in changes:
            await self.relations.validate_assignee(changes["assigned_to_id"])
        updated = await self.customers.update(
            customer_id,
            changes,
            owner_id=customer_owner_scope(actor),
            expected=expected,
        )
        if updated is None:
            raise CustomerNotFound("Resource not found")
        self._log_sensitive_changes(previous, updated, actor)
        return updated

    @staticmethod
    def _log_sensitive_changes(
        previous: Customer, updated: Customer, actor: User
    ) -> None:
        log_reassignment(
            "customer",
            updated.id,
            previous_id=previous.assigned_to_id,
            current_id=updated.assigned_to_id,
            actor=actor,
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
