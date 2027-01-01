from collections.abc import Sequence

from app.modules.catalog.domain.entities.service import Service
from app.modules.catalog.domain.repositories.service_repository import (
    ServiceCriteria,
    ServiceRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import require_active_user


class ListServicesUseCase:
    def __init__(self, services: ServiceRepository) -> None:
        self.services = services

    async def execute(
        self, criteria: ServiceCriteria, actor: User
    ) -> tuple[Sequence[Service], int]:
        require_active_user(actor)
        return await self.services.get_all(criteria)
