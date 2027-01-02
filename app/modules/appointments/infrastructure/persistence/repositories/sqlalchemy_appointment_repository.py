from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.appointments.domain.entities.appointment import Appointment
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


class SQLAlchemyAppointmentRepository(
    MappedCRMRepository[Appointment, AppointmentModel]
):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(CRMRepository(AppointmentModel, db), to_domain, to_new_model)
