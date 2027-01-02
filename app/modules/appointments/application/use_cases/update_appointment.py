from collections.abc import Mapping
from dataclasses import replace
from uuid import UUID

from app.modules.appointments.application.dto.appointment import AppointmentChanges
from app.modules.appointments.application.use_cases.get_appointment import (
    GetAppointmentUseCase,
)
from app.modules.appointments.domain.entities.appointment import Appointment
from app.modules.appointments.domain.exceptions import AppointmentNotFound
from app.modules.appointments.domain.repositories.appointment_repository import (
    AppointmentRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.reassignment_log import log_reassignment
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.domain.policies.unmodified import ensure_unmodified


class UpdateAppointmentUseCase:
    def __init__(
        self, appointments: AppointmentRepository, relations: CRMRelations
    ) -> None:
        self.appointments = appointments
        self.relations = relations

    async def execute(
        self,
        appointment_id: UUID,
        changes: AppointmentChanges,
        actor: User,
        expected: Mapping[str, object] | None = None,
    ) -> Appointment:
        previous = await GetAppointmentUseCase(self.appointments).execute(
            appointment_id, actor
        )
        ensure_unmodified(previous, expected)
        # Reconstruir la entidad valida el intervalo resultante, aunque solo
        # cambie uno de sus extremos.
        replace(previous, **changes)
        await self.relations.validate_links(changes, actor, previous)
        updated = await self.appointments.update(
            appointment_id,
            changes,
            owner_id=customer_owner_scope(actor),
            expected=expected,
        )
        if updated is None:
            raise AppointmentNotFound("Resource not found")
        log_reassignment(
            "appointment",
            updated.id,
            previous_id=previous.assigned_to_id,
            current_id=updated.assigned_to_id,
            actor=actor,
        )
        return updated
