from collections.abc import Mapping, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.domain.entities.service import Service
from app.modules.catalog.domain.repositories.service_repository import (
    ServiceCriteria,
    ServiceRepository,
)
from app.modules.catalog.infrastructure.persistence.mappers.service_mapper import (
    to_domain,
    to_new_model,
)
from app.modules.catalog.infrastructure.persistence.models.service import (
    Service as ServiceModel,
)
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)


class _ServiceRecords(CRMRepository[ServiceModel]):
    search_fields = ("name", "category")


class SQLAlchemyServiceRepository(ServiceRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._records = _ServiceRecords(ServiceModel, db)

    async def create(self, service: Service) -> Service:
        return to_domain(await self._records.create(to_new_model(service)))

    async def update(
        self, service_id: UUID, changes: Mapping[str, object]
    ) -> Service | None:
        model = await self._records.get_by_id(service_id)
        if model is None:
            return None
        return to_domain(await self._records.update(model, changes))

    async def get_by_id(self, service_id: UUID) -> Service | None:
        model = await self._records.get_by_id(service_id)
        return to_domain(model) if model else None

    async def get_all(self, criteria: ServiceCriteria) -> tuple[Sequence[Service], int]:
        models, total = await self._records.get_all(criteria)
        return [to_domain(model) for model in models], total
