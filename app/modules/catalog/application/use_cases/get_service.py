from uuid import UUID

from app.modules.catalog.domain.entities.service import Service
from app.modules.catalog.domain.exceptions import ServiceNotFound
from app.modules.catalog.domain.repositories.service_repository import ServiceRepository
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import require_active_user


class GetServiceUseCase:
    def __init__(self, services: ServiceRepository) -> None:
        self.services = services

    async def execute(self, service_id: UUID, actor: User) -> Service:
        require_active_user(actor)
        service = await self.services.get_by_id(service_id)
        if service is None:
            raise ServiceNotFound("Resource not found")
        return service
