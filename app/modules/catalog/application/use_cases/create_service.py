from app.modules.catalog.application.dto.service import CreateService
from app.modules.catalog.domain.entities.service import Service
from app.modules.catalog.domain.repositories.service_repository import ServiceRepository
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import require_administrator


class CreateServiceUseCase:
    def __init__(self, services: ServiceRepository) -> None:
        self.services = services

    async def execute(self, data: CreateService, actor: User) -> Service:
        require_administrator(actor)
        return await self.services.create(
            Service(
                id=None,  # Lo asigna el adaptador de persistencia.
                name=data.name,
                description=data.description,
                category=data.category,
                is_active=data.is_active,
                created_at=None,
                updated_at=None,
            )
        )
