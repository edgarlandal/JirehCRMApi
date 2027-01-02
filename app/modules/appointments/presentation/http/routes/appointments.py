from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.appointments.application.dto.appointment import (
    AppointmentChanges,
    CreateAppointment,
)
from app.modules.appointments.application.use_cases.create_appointment import (
    CreateAppointmentUseCase,
)
from app.modules.appointments.application.use_cases.get_appointment import (
    GetAppointmentUseCase,
)
from app.modules.appointments.application.use_cases.list_appointments import (
    ListAppointmentsUseCase,
)
from app.modules.appointments.application.use_cases.update_appointment import (
    UpdateAppointmentUseCase,
)
from app.modules.appointments.domain.repositories.appointment_repository import (
    AppointmentCriteria,
    AppointmentRepository,
)
from app.modules.appointments.presentation.http.dependencies import (
    get_appointment_repository,
)
from app.modules.appointments.presentation.http.schemas.appointment import (
    AppointmentCreate,
    AppointmentFilters,
    AppointmentResponse,
    AppointmentUpdate,
)
from app.modules.auth.presentation.http.dependencies import ActiveUser
from app.schemas.pagination import PaginateResponse
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations

router = APIRouter(prefix="/appointments", tags=["Appointment"])
Appointments = Annotated[AppointmentRepository, Depends(get_appointment_repository)]
Relations = Annotated[CRMRelations, Depends(get_crm_relations)]


@router.post(
    "", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED
)
async def create_appointment(
    data: AppointmentCreate,
    actor: ActiveUser,
    appointments: Appointments,
    relations: Relations,
):
    return await CreateAppointmentUseCase(appointments, relations).execute(
        CreateAppointment(**data.model_dump()), actor
    )


@router.get("", response_model=PaginateResponse[AppointmentResponse])
async def list_appointments(
    filters: Annotated[AppointmentFilters, Query()],
    actor: ActiveUser,
    appointments: Appointments,
):
    records, total = await ListAppointmentsUseCase(appointments).execute(
        AppointmentCriteria(**filters.model_dump()), actor
    )
    return PaginateResponse[AppointmentResponse](
        items=[AppointmentResponse.model_validate(record) for record in records],
        total=total,
        limit=filters.limit,
        offset=filters.offset,
    )


@router.get("/{appointment_id}", response_model=AppointmentResponse)
async def get_appointment(
    appointment_id: UUID, actor: ActiveUser, appointments: Appointments
):
    return await GetAppointmentUseCase(appointments).execute(appointment_id, actor)


@router.patch("/{appointment_id}", response_model=AppointmentResponse)
async def update_appointment(
    appointment_id: UUID,
    data: AppointmentUpdate,
    actor: ActiveUser,
    appointments: Appointments,
    relations: Relations,
):
    return await UpdateAppointmentUseCase(appointments, relations).execute(
        appointment_id,
        AppointmentChanges(**data.changes()),
        actor,
        data.expected(),
    )
