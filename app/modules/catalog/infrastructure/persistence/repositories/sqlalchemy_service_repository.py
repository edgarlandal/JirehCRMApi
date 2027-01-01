from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.domain.entities.service import Service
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
from app.shared.crm.infrastructure.persistence.repositories.mapped_crm_repository import (
    MappedCRMRepository,
)


class _ServiceRecords(CRMRepository[ServiceModel]):
    search_fields = ("name", "category")


class SQLAlchemyServiceRepository(MappedCRMRepository[Service, ServiceModel]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(_ServiceRecords(ServiceModel, db), to_domain, to_new_model)
