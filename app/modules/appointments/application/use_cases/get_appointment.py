from uuid import UUID

from app.modules.appointments.domain.entities.appointment import Appointment
from app.modules.appointments.domain.exceptions import AppointmentNotFound
from app.modules.appointments.domain.repositories.appointment_repository import (
    AppointmentRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class GetAppointmentUseCase:
    def __init__(self, appointments: AppointmentRepository) -> None:
        self.appointments = appointments

    async def execute(self, appointment_id: UUID, actor: User) -> Appointment:
        appointment = await self.appointments.get_by_id(
            appointment_id, owner_id=customer_owner_scope(actor)
        )
        if appointment is None:
            raise AppointmentNotFound("Resource not found")
        return appointment
