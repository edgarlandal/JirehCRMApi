from collections.abc import Sequence

from app.modules.appointments.domain.entities.appointment import Appointment
from app.modules.appointments.domain.repositories.appointment_repository import (
    AppointmentCriteria,
    AppointmentRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class ListAppointmentsUseCase:
    def __init__(self, appointments: AppointmentRepository) -> None:
        self.appointments = appointments

    async def execute(
        self, criteria: AppointmentCriteria, actor: User
    ) -> tuple[Sequence[Appointment], int]:
        return await self.appointments.get_all(
            criteria, owner_id=customer_owner_scope(actor)
        )
