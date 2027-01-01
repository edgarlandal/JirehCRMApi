from uuid import UUID

from app.modules.catalog.application.dto.service import ServiceChanges
from app.modules.catalog.application.use_cases.update_service import (
    UpdateServiceUseCase,
)
from app.modules.catalog.domain.entities.service import Service
from app.modules.catalog.domain.repositories.service_repository import ServiceRepository
from app.modules.users.domain.entities.user import User


class DeactivateServiceUseCase:
    def __init__(self, services: ServiceRepository) -> None:
        self.services = services

    async def execute(self, service_id: UUID, actor: User) -> Service:
        return await UpdateServiceUseCase(self.services).execute(
            service_id, ServiceChanges(is_active=False), actor
        )
