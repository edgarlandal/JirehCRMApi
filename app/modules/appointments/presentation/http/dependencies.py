from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.appointments.application.use_cases.appointment import (
    AppointmentService,
)
from app.modules.appointments.infrastructure.persistence.repositories.appointment import (
    AppointmentRepository,
)
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations


def get_appointment_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> AppointmentRepository:
    return AppointmentRepository(db=db)


def get_appointment_service(
    repo: Annotated[AppointmentRepository, Depends(get_appointment_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> AppointmentService:
    return AppointmentService(repo, relations)
