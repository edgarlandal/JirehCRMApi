from collections.abc import Mapping
from uuid import UUID

from app.modules.catalog.application.dto.service import ServiceChanges
from app.modules.catalog.domain.entities.service import Service
from app.modules.catalog.domain.exceptions import ServiceNotFound
from app.modules.catalog.domain.repositories.service_repository import ServiceRepository
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import require_administrator


class UpdateServiceUseCase:
    def __init__(self, services: ServiceRepository) -> None:
        self.services = services

    async def execute(
        self,
        service_id: UUID,
        changes: ServiceChanges,
        actor: User,
        expected: Mapping[str, object] | None = None,
    ) -> Service:
        require_administrator(actor)
        service = await self.services.update(service_id, changes, expected=expected)
        if service is None:
            raise ServiceNotFound("Resource not found")
        return service
