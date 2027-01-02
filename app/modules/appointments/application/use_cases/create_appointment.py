from app.modules.appointments.application.dto.appointment import CreateAppointment
from app.modules.appointments.domain.entities.appointment import Appointment
from app.modules.appointments.domain.repositories.appointment_repository import (
    AppointmentRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class CreateAppointmentUseCase:
    def __init__(
        self, appointments: AppointmentRepository, relations: CRMRelations
    ) -> None:
        self.appointments = appointments
        self.relations = relations

    async def execute(self, data: CreateAppointment, actor: User) -> Appointment:
        appointment = Appointment(
            id=None,  # Lo asigna el adaptador de persistencia.
            customer_id=data.customer_id,
            contact_id=data.contact_id,
            assigned_to_id=data.assigned_to_id,
            created_by_id=actor.id,
            title=data.title,
            description=data.description,
            starts_at=data.starts_at,
            ends_at=data.ends_at,
            status=data.status,
            location=data.location,
            meeting_url=data.meeting_url,
            created_at=None,
            updated_at=None,
        )
        await self.relations.validate_links(
            {
                "customer_id": data.customer_id,
                "contact_id": data.contact_id,
                "assigned_to_id": data.assigned_to_id,
            },
            actor,
        )
        return await self.appointments.create(appointment)
