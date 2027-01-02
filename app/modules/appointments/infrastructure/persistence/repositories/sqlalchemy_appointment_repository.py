from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.appointments.domain.entities.appointment import Appointment
from app.modules.appointments.domain.enums import SortOrder
from app.modules.appointments.domain.repositories.appointment_repository import (
    AppointmentCriteria,
)
from app.modules.appointments.infrastructure.persistence.mappers.appointment_mapper import (
    to_domain,
    to_new_model,
)
from app.modules.appointments.infrastructure.persistence.models.appointment import (
    Appointment as AppointmentModel,
)
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)
from app.shared.crm.infrastructure.persistence.repositories.mapped_crm_repository import (
    MappedCRMRepository,
)


class _AppointmentRecords(CRMRepository[AppointmentModel]):
    def _ordering(self, filters: AppointmentCriteria) -> tuple[ColumnElement, ...]:
        if filters.order_by is None:
            return super()._ordering(filters)
        columns = (getattr(self.model, filters.order_by.value), self.model.id)
        if filters.order == SortOrder.DESC:
            return tuple(column.desc() for column in columns)
        return tuple(column.asc() for column in columns)


class SQLAlchemyAppointmentRepository(
    MappedCRMRepository[Appointment, AppointmentModel]
):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(
            _AppointmentRecords(AppointmentModel, db), to_domain, to_new_model
        )
