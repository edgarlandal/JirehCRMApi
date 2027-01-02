from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.appointments.domain.enums import AppointmentStatus
from app.modules.appointments.domain.exceptions import InvalidAppointmentInterval
from app.modules.appointments.domain.helpers import normalize_utc


@dataclass
class Appointment:
    id: UUID | None
    customer_id: UUID
    contact_id: UUID | None
    assigned_to_id: UUID
    created_by_id: UUID
    title: str
    description: str | None
    starts_at: datetime
    ends_at: datetime
    status: AppointmentStatus
    location: str | None
    meeting_url: str | None
    created_at: datetime | None
    updated_at: datetime | None
    # Solo de lectura: los calcula la persistencia a partir de los identificadores.
    customer_name: str | None = None
    contact_name: str | None = None
    assigned_to_name: str | None = None
    created_by_name: str | None = None

    def __post_init__(self) -> None:
        if normalize_utc(self.ends_at) <= normalize_utc(self.starts_at):
            raise InvalidAppointmentInterval("ends_at must be after starts_at")
