"""Contrato de persistencia de citas."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.appointments.domain.entities.appointment import Appointment
from app.modules.appointments.domain.enums import (
    AppointmentOrderField,
    AppointmentStatus,
    SortOrder,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class AppointmentCriteria:
    """Filtros y página del listado; un filtro en ``None`` no se aplica."""

    customer_id: UUID | None = None
    contact_id: UUID | None = None
    assigned_to_id: UUID | None = None
    status: AppointmentStatus | None = None
    starts_from: datetime | None = None
    starts_until: datetime | None = None
    created_from: datetime | None = None
    created_until: datetime | None = None
    order_by: AppointmentOrderField | None = None
    order: SortOrder | None = None
    limit: int = 20
    offset: int = 0


class AppointmentRepository(Protocol):
    """``owner_id`` limita a los clientes de un responsable; ``None`` no limita."""

    async def create(self, appointment: Appointment, /) -> Appointment: ...

    async def update(
        self,
        appointment_id: UUID,
        changes: Mapping[str, object],
        /,
        *,
        owner_id: UUID | None = None,
        expected: Mapping[str, object] | None = None,
    ) -> Appointment | None:
        """Rechaza el cambio si algún valor guardado ya no es el de ``expected``."""
        ...

    async def get_by_id(
        self, appointment_id: UUID, /, *, owner_id: UUID | None = None
    ) -> Appointment | None: ...

    async def get_all(
        self, criteria: AppointmentCriteria, /, *, owner_id: UUID | None = None
    ) -> tuple[Sequence[Appointment], int]: ...
