from app.modules.customers.application.dto.customer import CreateCustomer
from app.modules.customers.domain.entities.customer import Customer
from app.modules.customers.domain.repositories.customer_repository import (
    CustomerRepository,
)
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.shared.crm.application.use_cases.crm_access import require_active_user
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class CreateCustomerUseCase:
    def __init__(self, customers: CustomerRepository, relations: CRMRelations) -> None:
        self.customers = customers
        self.relations = relations

    async def execute(self, data: CreateCustomer, actor: User) -> Customer:
        require_active_user(actor)
        # Un empleado siempre es responsable de los clientes que crea.
        assigned_to_id = (
            actor.id if actor.role == UserRole.USER else data.assigned_to_id
        )
        await self.relations.validate_assignee(assigned_to_id)
        return await self.customers.create(
            Customer(
                id=None,  # Lo asigna el adaptador de persistencia.
                name=data.name,
                customer_type=data.customer_type,
                status=data.status,
                tax_id=data.tax_id,
                notes=data.notes,
                assigned_to_id=assigned_to_id,
                created_by_id=actor.id,
                created_at=None,
                updated_at=None,
            )
        )
