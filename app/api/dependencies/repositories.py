from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.appointments.infrastructure.persistence.repositories.appointment import AppointmentRepository
from app.modules.contacts.infrastructure.persistence.repositories.contact import ContactRepository
from app.modules.customers.infrastructure.persistence.repositories.customer import CustomerRepository
from app.modules.interactions.infrastructure.persistence.repositories.interaction import InteractionRepository
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_refresh_token_repository import RefreshTokenRepository
from app.modules.catalog.infrastructure.persistence.repositories.service import ServiceRepository
from app.modules.tickets.infrastructure.persistence.repositories.ticket import TicketRepository
from app.modules.ticket_comments.infrastructure.persistence.repositories.ticket_comment import TicketCommentRepository
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_legacy_user_repository import UserRepository


def get_user_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> UserRepository:
    return UserRepository(db=db)


def get_refresh_token_repository(
    db: Annotated[
        AsyncSession,
        Depends(get_async_db),
    ],
) -> RefreshTokenRepository:
    return RefreshTokenRepository(db=db)


def get_customer_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> CustomerRepository:
    return CustomerRepository(db=db)


def get_contact_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> ContactRepository:
    return ContactRepository(db=db)


def get_service_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> ServiceRepository:
    return ServiceRepository(db=db)


def get_interaction_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> InteractionRepository:
    return InteractionRepository(db=db)


def get_appointment_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> AppointmentRepository:
    return AppointmentRepository(db=db)


def get_ticket_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TicketRepository:
    return TicketRepository(db=db)


def get_ticket_comment_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TicketCommentRepository:
    return TicketCommentRepository(db=db)
