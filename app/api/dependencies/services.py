from typing import Annotated

from fastapi import Depends

from app.api.dependencies.repositories import (
    get_appointment_repository,
    get_contact_repository,
    get_customer_repository,
    get_interaction_repository,
    get_refresh_token_repository,
    get_service_repository,
    get_ticket_comment_repository,
    get_ticket_repository,
    get_user_repository,
)
from app.modules.appointments.infrastructure.persistence.repositories.appointment import AppointmentRepository
from app.modules.contacts.infrastructure.persistence.repositories.contact import ContactRepository
from app.modules.customers.infrastructure.persistence.repositories.customer import CustomerRepository
from app.modules.interactions.infrastructure.persistence.repositories.interaction import InteractionRepository
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_refresh_token_repository import RefreshTokenRepository
from app.modules.catalog.infrastructure.persistence.repositories.service import ServiceRepository
from app.modules.tickets.infrastructure.persistence.repositories.ticket import TicketRepository
from app.modules.ticket_comments.infrastructure.persistence.repositories.ticket_comment import TicketCommentRepository
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_legacy_user_repository import UserRepository
from app.modules.appointments.application.use_cases.appointment import AppointmentService
from app.modules.users.application.use_cases.authenticate import AuthService
from app.modules.contacts.application.use_cases.contact import ContactService
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.modules.customers.application.use_cases.customer import CustomerService
from app.modules.interactions.application.use_cases.interaction import InteractionService
from app.modules.catalog.application.use_cases.service_catalog import ServiceCatalogService
from app.modules.tickets.application.use_cases.ticket import TicketService
from app.modules.ticket_comments.application.use_cases.ticket_comment import TicketCommentService
from app.modules.users.application.use_cases.legacy_user_service import UserService


def get_user_service(
    repo: Annotated[UserRepository, Depends(get_user_repository)],
) -> UserService:
    return UserService(repo)


def get_auth_service(
    repo: Annotated[UserRepository, Depends(get_user_repository)],
    refresh_repo: Annotated[
        RefreshTokenRepository, Depends(get_refresh_token_repository)
    ],
):
    return AuthService(user_repo=repo, refresh_repo=refresh_repo)


def get_crm_relations(
    customers: Annotated[CustomerRepository, Depends(get_customer_repository)],
    contacts: Annotated[ContactRepository, Depends(get_contact_repository)],
    users: Annotated[UserRepository, Depends(get_user_repository)],
    catalog: Annotated[ServiceRepository, Depends(get_service_repository)],
) -> CRMRelations:
    return CRMRelations(
        customers=customers, contacts=contacts, users=users, catalog=catalog
    )


def get_customer_service(
    repo: Annotated[CustomerRepository, Depends(get_customer_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> CustomerService:
    return CustomerService(repo, relations)


def get_contact_service(
    repo: Annotated[ContactRepository, Depends(get_contact_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> ContactService:
    return ContactService(repo, relations)


def get_service_catalog_service(
    repo: Annotated[ServiceRepository, Depends(get_service_repository)],
) -> ServiceCatalogService:
    return ServiceCatalogService(repo)


def get_interaction_service(
    repo: Annotated[InteractionRepository, Depends(get_interaction_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> InteractionService:
    return InteractionService(repo, relations)


def get_appointment_service(
    repo: Annotated[AppointmentRepository, Depends(get_appointment_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> AppointmentService:
    return AppointmentService(repo, relations)


def get_ticket_service(
    repo: Annotated[TicketRepository, Depends(get_ticket_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> TicketService:
    return TicketService(repo, relations)


def get_ticket_comment_service(
    repo: Annotated[TicketCommentRepository, Depends(get_ticket_comment_repository)],
    tickets: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketCommentService:
    return TicketCommentService(repo, tickets)
