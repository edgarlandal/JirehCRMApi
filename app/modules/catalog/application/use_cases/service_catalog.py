from uuid import UUID

from app.modules.catalog.application.dto.service import (
    ServiceCreate,
    ServiceResponse,
    ServiceUpdate,
)
from app.modules.catalog.infrastructure.persistence.models.service import Service
from app.modules.users.infrastructure.persistence.models.user_model import User
from app.shared.crm.application.use_cases.crm_base import CRMService


class ServiceCatalogService(CRMService[Service]):
    response_schema = ServiceResponse
    catalog = True

    async def create(self, data: ServiceCreate, actor: User) -> Service:
        self.require_admin(actor)
        return await self._create_record(Service(**data.model_dump()))

    async def update(
        self, record_id: UUID, data: ServiceUpdate, actor: User
    ) -> Service:
        self.require_admin(actor)
        record = await self.get_by_id(record_id, actor)
        return await self._update_record(record, data.model_dump(exclude_unset=True))

    async def deactivate(self, record_id: UUID, actor: User) -> Service:
        return await self.update(record_id, ServiceUpdate(is_active=False), actor)
