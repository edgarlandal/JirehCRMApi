from dataclasses import dataclass
from datetime import datetime
from typing import TypedDict
from uuid import UUID

from app.modules.appointments.domain.enums import AppointmentStatus


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateAppointment:
    customer_id: UUID
    contact_id: UUID | None = None
    assigned_to_id: UUID
    title: str
    description: str | None = None
    starts_at: datetime
    ends_at: datetime
    status: AppointmentStatus = AppointmentStatus.SCHEDULED
    location: str | None = None
    meeting_url: str | None = None


class AppointmentChanges(TypedDict, total=False):
    """Solo los campos enviados: omitir conserva el valor y ``None`` lo borra."""

    contact_id: UUID | None
    assigned_to_id: UUID
    title: str
    description: str | None
    starts_at: datetime
    ends_at: datetime
    status: AppointmentStatus
    location: str | None
    meeting_url: str | None
