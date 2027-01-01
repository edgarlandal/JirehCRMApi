from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.appointments.infrastructure.persistence.models.appointment import (
    Appointment,
)
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)


class AppointmentRepository(CRMRepository[Appointment]):
    def __init__(self, db: AsyncSession):
        super().__init__(Appointment, db)
