from app.modules.appointments.domain.entities.appointment import Appointment
from app.modules.appointments.infrastructure.persistence.models.appointment import (
    Appointment as AppointmentModel,
)


def to_domain(model: AppointmentModel) -> Appointment:
    return Appointment(
        id=model.id,
        customer_id=model.customer_id,
        contact_id=model.contact_id,
        assigned_to_id=model.assigned_to_id,
        created_by_id=model.created_by_id,
        title=model.title,
        description=model.description,
        starts_at=model.starts_at,
        ends_at=model.ends_at,
        status=model.status,
        location=model.location,
        meeting_url=model.meeting_url,
        created_at=model.created_at,
        updated_at=model.updated_at,
        customer_name=model.customer_name,
        contact_name=model.contact_name,
        assigned_to_name=model.assigned_to_name,
        created_by_name=model.created_by_name,
    )


def to_new_model(appointment: Appointment) -> AppointmentModel:
    """El identificador y las fechas de registro los asigna el modelo."""
    return AppointmentModel(
        customer_id=appointment.customer_id,
        contact_id=appointment.contact_id,
        assigned_to_id=appointment.assigned_to_id,
        created_by_id=appointment.created_by_id,
        title=appointment.title,
        description=appointment.description,
        starts_at=appointment.starts_at,
        ends_at=appointment.ends_at,
        status=appointment.status,
        location=appointment.location,
        meeting_url=appointment.meeting_url,
    )
