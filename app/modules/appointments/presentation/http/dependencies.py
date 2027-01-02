from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.appointments.domain.repositories.appointment_repository import (
    AppointmentRepository,
)
from app.modules.appointments.infrastructure.persistence.repositories.sqlalchemy_appointment_repository import (
    SQLAlchemyAppointmentRepository,
)


def get_appointment_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> AppointmentRepository:
    return SQLAlchemyAppointmentRepository(db)
