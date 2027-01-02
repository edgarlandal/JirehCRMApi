from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import delete, event, inspect, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import selectinload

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
)
from app.modules.appointments.infrastructure.persistence.models.appointment import (
    Appointment,
)
from app.modules.appointments.infrastructure.persistence.repositories.sqlalchemy_appointment_repository import (
    SQLAlchemyAppointmentRepository,
)
from app.modules.appointments.presentation.http.schemas.appointment import (
    AppointmentCreate,
    AppointmentFilters,
    AppointmentResponse,
    AppointmentUpdate,
)
from app.modules.catalog.application.dto.service import CreateService
from app.modules.catalog.application.use_cases.create_service import (
    CreateServiceUseCase,
)
from app.modules.catalog.application.use_cases.deactivate_service import (
    DeactivateServiceUseCase,
)
from app.modules.catalog.application.use_cases.list_services import ListServicesUseCase
from app.modules.catalog.domain.repositories.service_repository import ServiceCriteria
from app.modules.catalog.infrastructure.persistence.models.service import Service
from app.modules.catalog.infrastructure.persistence.repositories.sqlalchemy_service_repository import (
    SQLAlchemyServiceRepository,
)
from app.modules.contacts.application.dto.contact import ContactChanges, CreateContact
from app.modules.contacts.application.use_cases.create_contact import (
    CreateContactUseCase,
)
from app.modules.contacts.application.use_cases.get_contact import GetContactUseCase
from app.modules.contacts.application.use_cases.list_contacts import (
    ListContactsUseCase,
)
from app.modules.contacts.application.use_cases.update_contact import (
    UpdateContactUseCase,
)
from app.modules.contacts.domain.repositories.contact_repository import ContactCriteria
from app.modules.contacts.infrastructure.persistence.models.contact import Contact
from app.modules.contacts.infrastructure.persistence.repositories.sqlalchemy_contact_repository import (
    SQLAlchemyContactRepository,
)
from app.modules.contacts.presentation.http.schemas.contact import (
    ContactCreate,
    ContactFilters,
    ContactUpdate,
)
from app.modules.customers.application.dto.customer import (
    CreateCustomer,
    CustomerChanges,
)
from app.modules.customers.application.use_cases.archive_customer import (
    ArchiveCustomerUseCase,
)
from app.modules.customers.application.use_cases.create_customer import (
    CreateCustomerUseCase,
)
from app.modules.customers.application.use_cases.get_customer import GetCustomerUseCase
from app.modules.customers.application.use_cases.list_customers import (
    ListCustomersUseCase,
)
from app.modules.customers.application.use_cases.update_customer import (
    UpdateCustomerUseCase,
)
from app.modules.customers.domain.enums import CustomerStatus
from app.modules.customers.domain.repositories.customer_repository import (
    CustomerCriteria,
)
from app.modules.customers.infrastructure.persistence.models.customer import Customer
from app.modules.customers.infrastructure.persistence.repositories.sqlalchemy_customer_repository import (
    SQLAlchemyCustomerRepository,
)
from app.modules.customers.presentation.http.schemas.customer import (
    CustomerCreate,
    CustomerFilters,
    CustomerUpdate,
)
from app.modules.interactions.application.dto.interaction import (
    CreateInteraction,
    InteractionChanges,
)
from app.modules.interactions.application.use_cases.create_interaction import (
    CreateInteractionUseCase,
)
from app.modules.interactions.application.use_cases.get_interaction import (
    GetInteractionUseCase,
)
from app.modules.interactions.application.use_cases.list_interactions import (
    ListInteractionsUseCase,
)
from app.modules.interactions.application.use_cases.update_interaction import (
    UpdateInteractionUseCase,
)
from app.modules.interactions.domain.repositories.interaction_repository import (
    InteractionCriteria,
)
from app.modules.interactions.infrastructure.persistence.models.interaction import (
    Interaction,
)
from app.modules.interactions.infrastructure.persistence.repositories.sqlalchemy_interaction_repository import (
    SQLAlchemyInteractionRepository,
)
from app.modules.interactions.presentation.http.schemas.interaction import (
    InteractionCreate,
    InteractionFilters,
    InteractionUpdate,
)
from app.modules.ticket_comments.application.dto.ticket_comment import (
    CreateTicketComment,
    TicketCommentChanges,
)
from app.modules.ticket_comments.application.use_cases.create_ticket_comment import (
    CreateTicketCommentUseCase,
)
from app.modules.ticket_comments.application.use_cases.get_ticket_comment import (
    GetTicketCommentUseCase,
)
from app.modules.ticket_comments.application.use_cases.list_ticket_comments import (
    ListTicketCommentsUseCase,
)
from app.modules.ticket_comments.application.use_cases.update_ticket_comment import (
    UpdateTicketCommentUseCase,
)
from app.modules.ticket_comments.domain.repositories.ticket_comment_repository import (
    TicketCommentCriteria,
)
from app.modules.ticket_comments.infrastructure.persistence.models.ticket_comment import (
    TicketComment,
)
from app.modules.ticket_comments.infrastructure.persistence.repositories.sqlalchemy_ticket_comment_repository import (
    SQLAlchemyTicketCommentRepository,
)
from app.modules.ticket_comments.presentation.http.schemas.ticket_comment import (
    TicketCommentCreate,
    TicketCommentFilters,
    TicketCommentUpdate,
)
from app.modules.tickets.application.dto.ticket import CreateTicket, TicketChanges
from app.modules.tickets.application.use_cases.create_ticket import CreateTicketUseCase
from app.modules.tickets.application.use_cases.get_ticket import GetTicketUseCase
from app.modules.tickets.application.use_cases.list_tickets import ListTicketsUseCase
from app.modules.tickets.application.use_cases.update_ticket import UpdateTicketUseCase
from app.modules.tickets.domain.enums import TicketStatus
from app.modules.tickets.domain.policies.transitions import TICKET_TRANSITIONS
from app.modules.tickets.domain.repositories.ticket_repository import TicketCriteria
from app.modules.tickets.infrastructure.persistence.models.ticket import Ticket
from app.modules.tickets.infrastructure.persistence.repositories.sqlalchemy_ticket_repository import (
    SQLAlchemyTicketRepository,
)
from app.modules.tickets.presentation.http.schemas.ticket import (
    TicketCreate,
    TicketFilters,
    TicketResponse,
    TicketUpdate,
)
from app.modules.users.application.use_cases.delete_user import DeleteUserUseCase
from app.modules.users.domain.enums import UserRole
from app.modules.users.domain.exceptions import UserHasHistory
from app.modules.users.infrastructure.persistence.models.user_model import User
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_user_repository import (
    SQLAlchemyUserRepository,
)
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.domain.exceptions import (
    CRMAccessDenied,
    CRMConflict,
    CRMInvalidOperation,
    CRMRecordNotFound,
)


class CustomerOperations:
    """Ofrece los casos de uso con una misma forma para todos los recursos."""

    def __init__(self, repo, relations):
        self.repo = repo
        self.relations = relations

    async def create(self, data, actor):
        return await CreateCustomerUseCase(self.repo, self.relations).execute(
            CreateCustomer(**data.model_dump()), actor
        )

    async def update(self, record_id, data, actor):
        return await UpdateCustomerUseCase(self.repo, self.relations).execute(
            record_id, CustomerChanges(**data.model_dump(exclude_unset=True)), actor
        )

    async def archive(self, record_id, actor):
        return await ArchiveCustomerUseCase(self.repo, self.relations).execute(
            record_id, actor
        )

    async def get_by_id(self, record_id, actor):
        return await GetCustomerUseCase(self.repo).execute(record_id, actor)

    async def get_all(self, filters, actor):
        items, total = await ListCustomersUseCase(self.repo).execute(
            CustomerCriteria(**filters.model_dump()), actor
        )
        return SimpleNamespace(items=items, total=total)


class ContactOperations:
    """Ofrece los casos de uso con una misma forma para todos los recursos."""

    def __init__(self, repo, relations):
        self.repo = repo
        self.relations = relations

    async def create(self, data, actor):
        return await CreateContactUseCase(self.repo, self.relations).execute(
            CreateContact(**data.model_dump()), actor
        )

    async def update(self, record_id, data, actor):
        return await UpdateContactUseCase(self.repo).execute(
            record_id, ContactChanges(**data.model_dump(exclude_unset=True)), actor
        )

    async def get_by_id(self, record_id, actor):
        return await GetContactUseCase(self.repo).execute(record_id, actor)

    async def get_all(self, filters, actor):
        items, total = await ListContactsUseCase(self.repo).execute(
            ContactCriteria(**filters.model_dump()), actor
        )
        return SimpleNamespace(items=items, total=total)


class InteractionOperations:
    """Ofrece los casos de uso con una misma forma para todos los recursos."""

    def __init__(self, repo, relations):
        self.repo = repo
        self.relations = relations

    async def create(self, data, actor):
        return await CreateInteractionUseCase(self.repo, self.relations).execute(
            CreateInteraction(**data.model_dump()), actor
        )

    async def update(self, record_id, data, actor):
        return await UpdateInteractionUseCase(self.repo, self.relations).execute(
            record_id, InteractionChanges(**data.model_dump(exclude_unset=True)), actor
        )

    async def get_by_id(self, record_id, actor):
        return await GetInteractionUseCase(self.repo).execute(record_id, actor)

    async def get_all(self, filters, actor):
        items, total = await ListInteractionsUseCase(self.repo).execute(
            InteractionCriteria(**filters.model_dump()), actor
        )
        return SimpleNamespace(items=items, total=total)


class AppointmentOperations:
    """Ofrece los casos de uso con una misma forma para todos los recursos."""

    def __init__(self, repo, relations):
        self.repo = repo
        self.relations = relations

    async def create(self, data, actor):
        return await CreateAppointmentUseCase(self.repo, self.relations).execute(
            CreateAppointment(**data.model_dump()), actor
        )

    async def update(self, record_id, data, actor):
        return await UpdateAppointmentUseCase(self.repo, self.relations).execute(
            record_id, AppointmentChanges(**data.model_dump(exclude_unset=True)), actor
        )

    async def get_by_id(self, record_id, actor):
        return await GetAppointmentUseCase(self.repo).execute(record_id, actor)

    async def get_all(self, filters, actor):
        items, total = await ListAppointmentsUseCase(self.repo).execute(
            AppointmentCriteria(**filters.model_dump()), actor
        )
        return SimpleNamespace(items=items, total=total)


class TicketOperations:
    """Ofrece los casos de uso con una misma forma para todos los recursos."""

    def __init__(self, repo, relations):
        self.repo = repo
        self.relations = relations

    async def create(self, data, actor):
        return await CreateTicketUseCase(self.repo, self.relations).execute(
            CreateTicket(**data.model_dump()), actor
        )

    async def update(self, record_id, data, actor):
        return await UpdateTicketUseCase(self.repo, self.relations).execute(
            record_id, TicketChanges(**data.model_dump(exclude_unset=True)), actor
        )

    async def get_by_id(self, record_id, actor):
        return await GetTicketUseCase(self.repo).execute(record_id, actor)

    async def get_all(self, filters, actor):
        items, total = await ListTicketsUseCase(self.repo).execute(
            TicketCriteria(**filters.model_dump()), actor
        )
        return SimpleNamespace(items=items, total=total)


class TicketCommentOperations:
    """Ofrece los casos de uso con una misma forma para todos los recursos."""

    def __init__(self, repo, get_ticket):
        self.repo = repo
        self.get_ticket = get_ticket

    async def create(self, data, actor):
        return await CreateTicketCommentUseCase(self.repo, self.get_ticket).execute(
            CreateTicketComment(**data.model_dump()), actor
        )

    async def update(self, record_id, data, actor):
        return await UpdateTicketCommentUseCase(self.repo).execute(
            record_id, TicketCommentChanges(**data.changes()), actor
        )

    async def get_by_id(self, record_id, actor):
        return await GetTicketCommentUseCase(self.repo).execute(record_id, actor)

    async def get_all(self, filters, actor):
        items, total = await ListTicketCommentsUseCase(
            self.repo, self.get_ticket
        ).execute(TicketCommentCriteria(**filters.model_dump()), actor)
        return SimpleNamespace(items=items, total=total)


@pytest_asyncio.fixture
async def crm(db_session, test_user, admin_user):
    relations = CRMRelations(
        customers=SQLAlchemyCustomerRepository(db_session),
        contacts=SQLAlchemyContactRepository(db_session),
        users=SQLAlchemyUserRepository(db_session),
        catalog=SQLAlchemyServiceRepository(db_session),
    )
    tickets = SQLAlchemyTicketRepository(db_session)
    services = SimpleNamespace(
        customer=CustomerOperations(
            SQLAlchemyCustomerRepository(db_session), relations
        ),
        contact=ContactOperations(SQLAlchemyContactRepository(db_session), relations),
        interaction=InteractionOperations(
            SQLAlchemyInteractionRepository(db_session), relations
        ),
        appointment=AppointmentOperations(
            SQLAlchemyAppointmentRepository(db_session), relations
        ),
        ticket=TicketOperations(tickets, relations),
        comment=TicketCommentOperations(
            SQLAlchemyTicketCommentRepository(db_session), GetTicketUseCase(tickets)
        ),
    )
    customer = await services.customer.create(
        CustomerCreate(name="ACME", customer_type="COMPANY"), test_user
    )
    contact = await services.contact.create(
        ContactCreate(
            customer_id=customer.id, firstname="Ana", email="ana@example.com"
        ),
        test_user,
    )
    service = await CreateServiceUseCase(
        SQLAlchemyServiceRepository(db_session)
    ).execute(CreateService(name="IT Support"), admin_user)
    ticket = await services.ticket.create(
        TicketCreate(
            customer_id=customer.id,
            contact_id=contact.id,
            service_id=service.id,
            subject="Network",
            description="Offline",
            assigned_to_id=test_user.id,
        ),
        test_user,
    )
    comment = await services.comment.create(
        TicketCommentCreate(ticket_id=ticket.id, body="Investigating"), test_user
    )
    now = datetime.now(UTC)
    interaction = await services.interaction.create(
        InteractionCreate(
            customer_id=customer.id,
            contact_id=contact.id,
            channel="CALL",
            summary="Initial call",
            occurred_at=now,
        ),
        test_user,
    )
    appointment = await services.appointment.create(
        AppointmentCreate(
            customer_id=customer.id,
            contact_id=contact.id,
            assigned_to_id=test_user.id,
            title="Diagnosis",
            starts_at=now,
            ends_at=now + timedelta(hours=1),
            meeting_url="https://example.com/meeting",
        ),
        test_user,
    )
    outsider = User(
        email="outsider@example.com",
        hashed_password="unused",
        firstname="Other",
        lastname="Employee",
        role=UserRole.USER,
        is_active=True,
    )
    db_session.add(outsider)
    await db_session.commit()
    return SimpleNamespace(
        services=services,
        customer=customer,
        contact=contact,
        service=service,
        ticket=ticket,
        comment=comment,
        interaction=interaction,
        appointment=appointment,
        outsider=outsider,
    )


async def test_relationships_and_async_serialization(crm, db_session, test_user):
    stmt = (
        select(Customer)
        .where(Customer.id == crm.customer.id)
        .options(
            selectinload(Customer.contacts),
            selectinload(Customer.interactions),
            selectinload(Customer.appointments),
            selectinload(Customer.tickets).selectinload(Ticket.comments),
            selectinload(Customer.assigned_to),
            selectinload(Customer.created_by),
        )
    )
    customer = (await db_session.scalars(stmt)).one()
    assert customer.contacts[0].id == crm.contact.id
    assert customer.interactions[0].id == crm.interaction.id
    assert customer.appointments[0].id == crm.appointment.id
    assert customer.tickets[0].comments[0].id == crm.comment.id
    assert customer.assigned_to.id == customer.created_by.id == test_user.id
    for model in (
        Customer,
        Contact,
        Service,
        Interaction,
        Appointment,
        Ticket,
        TicketComment,
    ):
        for relation in inspect(model).relationships:
            assert relation.back_populates and relation.passive_deletes == "all"
            assert not relation.cascade.delete and relation.lazy == "raise"
    statements = []

    def record_sql(*args):
        statements.append(args[2])

    event.listen(db_session.bind.sync_engine, "before_cursor_execute", record_sql)
    try:
        assert TicketResponse.model_validate(crm.ticket).id == crm.ticket.id
        assert (
            AppointmentResponse.model_validate(crm.appointment).id == crm.appointment.id
        )
        assert not statements
    finally:
        event.remove(db_session.bind.sync_engine, "before_cursor_execute", record_sql)


async def test_partial_updates_preserve_false_and_clear_null(crm, test_user):
    contact = await crm.services.contact.update(
        crm.contact.id, ContactUpdate(email=None, is_active=False), test_user
    )
    assert (
        contact.email is None
        and contact.is_active is False
        and contact.firstname == "Ana"
    )
    comment = await crm.services.comment.update(
        crm.comment.id, TicketCommentUpdate(is_internal=False), test_user
    )
    assert comment.is_internal is False and comment.body == "Investigating"
    ticket = await crm.services.ticket.update(
        crm.ticket.id, TicketUpdate(contact_id=None, assigned_to_id=None), test_user
    )
    assert (
        ticket.contact_id is None
        and ticket.assigned_to_id is None
        and ticket.subject == "Network"
    )


@pytest.mark.parametrize(
    "resource,filters,update",
    [
        ("customer", CustomerFilters, CustomerUpdate(name="Forbidden")),
        ("contact", ContactFilters, ContactUpdate(firstname="Forbidden")),
        ("interaction", InteractionFilters, InteractionUpdate(summary="Forbidden")),
        ("appointment", AppointmentFilters, AppointmentUpdate(title="Forbidden")),
        ("ticket", TicketFilters, TicketUpdate(subject="Forbidden")),
        ("comment", TicketCommentFilters, TicketCommentUpdate(body="Forbidden")),
    ],
)
async def test_access_scopes_reads_writes_lists_and_admin(
    crm, test_user, admin_user, resource, filters, update
):
    service = getattr(crm.services, resource)
    record = getattr(crm, resource)
    for operation in (
        lambda: service.get_by_id(record.id, crm.outsider),
        lambda: service.update(record.id, update, crm.outsider),
    ):
        with pytest.raises(CRMRecordNotFound):
            await operation()
    page = await service.get_all(filters(), crm.outsider)
    assert page.total == 0 and page.items == []
    assert (await service.get_all(filters(), test_user)).total == 1
    assert (await service.get_all(filters(), admin_user)).total == 1
    assert (await service.get_by_id(record.id, admin_user)).id == record.id


async def test_comments_check_ticket_access_before_create_or_list(crm):
    for operation in (
        lambda: crm.services.comment.create(
            TicketCommentCreate(ticket_id=crm.ticket.id, body="Attack"), crm.outsider
        ),
        lambda: crm.services.comment.get_all(
            TicketCommentFilters(ticket_id=crm.ticket.id), crm.outsider
        ),
    ):
        with pytest.raises(CRMRecordNotFound):
            await operation()


async def test_customer_assignment_and_reassignment(crm, test_user, admin_user):
    customer = await crm.services.customer.create(
        CustomerCreate(
            name="Own", customer_type="PERSON", assigned_to_id=admin_user.id
        ),
        test_user,
    )
    assert customer.assigned_to_id == customer.created_by_id == test_user.id
    with pytest.raises(CRMAccessDenied):
        await crm.services.customer.update(
            customer.id, CustomerUpdate(assigned_to_id=admin_user.id), test_user
        )
    await crm.services.customer.update(
        crm.customer.id, CustomerUpdate(assigned_to_id=crm.outsider.id), admin_user
    )
    assert (await crm.services.ticket.get_all(TicketFilters(), test_user)).total == 0
    assert (
        await crm.services.comment.get_all(TicketCommentFilters(), crm.outsider)
    ).total == 1


@pytest.mark.parametrize(
    "resource,create_schema,update_schema,extras",
    [
        (
            "ticket",
            TicketCreate,
            TicketUpdate,
            {"subject": "New", "description": "Details"},
        ),
        (
            "interaction",
            InteractionCreate,
            InteractionUpdate,
            {
                "channel": "NOTE",
                "summary": "Note",
                "occurred_at": datetime.now(UTC),
            },
        ),
        (
            "appointment",
            AppointmentCreate,
            AppointmentUpdate,
            {
                "title": "Visit",
                "starts_at": datetime.now(UTC),
                "ends_at": datetime.now(UTC) + timedelta(hours=1),
            },
        ),
    ],
)
async def test_contact_must_belong_to_customer_on_create_and_update(
    crm, test_user, resource, create_schema, update_schema, extras
):
    other = await crm.services.customer.create(
        CustomerCreate(name="Other", customer_type="PERSON"), test_user
    )
    contact = await crm.services.contact.create(
        ContactCreate(customer_id=other.id, firstname="Other"), test_user
    )
    payload = dict(extras, customer_id=crm.customer.id, contact_id=contact.id)
    if resource == "appointment":
        payload["assigned_to_id"] = test_user.id
    service = getattr(crm.services, resource)
    with pytest.raises(CRMInvalidOperation):
        await service.create(create_schema(**payload), test_user)
    with pytest.raises(CRMInvalidOperation):
        await service.update(
            getattr(crm, resource).id, update_schema(contact_id=contact.id), test_user
        )


async def test_appointment_partial_interval_and_database_constraint(
    crm, test_user, db_session
):
    for patch in (
        AppointmentUpdate(starts_at=datetime.now(UTC) + timedelta(days=1)),
        AppointmentUpdate(ends_at=datetime.now(UTC) - timedelta(days=1)),
    ):
        with pytest.raises(CRMInvalidOperation):
            await crm.services.appointment.update(crm.appointment.id, patch, test_user)
    now = datetime.now(UTC)
    updated = await crm.services.appointment.update(
        crm.appointment.id,
        AppointmentUpdate(
            starts_at=now, ends_at=now + timedelta(hours=2), meeting_url=None
        ),
        test_user,
    )
    assert updated.meeting_url is None
    db_session.add(
        Appointment(
            customer_id=crm.customer.id,
            assigned_to_id=test_user.id,
            created_by_id=test_user.id,
            title="Invalid",
            starts_at=now,
            ends_at=now,
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.parametrize("source", list(TicketStatus))
@pytest.mark.parametrize("target", list(TicketStatus))
async def test_ticket_transition_matrix(crm, test_user, db_session, source, target):
    ticket = await db_session.get(Ticket, crm.ticket.id)
    ticket.status = source
    now = datetime.now(UTC)
    ticket.resolved_at = (
        now if source in (TicketStatus.RESOLVED, TicketStatus.CLOSED) else None
    )
    ticket.closed_at = now if source == TicketStatus.CLOSED else None
    await db_session.commit()
    if target != source and target not in TICKET_TRANSITIONS[source]:
        with pytest.raises(CRMConflict):
            await crm.services.ticket.update(
                ticket.id, TicketUpdate(status=target), test_user
            )
        return
    ticket = await crm.services.ticket.update(
        ticket.id, TicketUpdate(status=target), test_user
    )
    assert ticket.status == target
    assert (ticket.resolved_at is not None) == (
        target in (TicketStatus.RESOLVED, TicketStatus.CLOSED)
    )
    assert (ticket.closed_at is not None) == (target == TicketStatus.CLOSED)
    if target == TicketStatus.CLOSED:
        assert ticket.closed_at >= ticket.resolved_at


async def test_catalog_permissions_and_disabled_associations(
    crm, test_user, admin_user, db_session
):
    services = SQLAlchemyServiceRepository(db_session)
    _, total = await ListServicesUseCase(services).execute(ServiceCriteria(), test_user)
    assert total == 1
    with pytest.raises(CRMAccessDenied):
        await CreateServiceUseCase(services).execute(
            CreateService(name="Forbidden"), test_user
        )
    await DeactivateServiceUseCase(services).execute(crm.service.id, admin_user)
    _, total = await ListServicesUseCase(services).execute(
        ServiceCriteria(is_active=False), test_user
    )
    assert total == 1
    with pytest.raises(CRMInvalidOperation):
        await crm.services.ticket.create(
            TicketCreate(
                customer_id=crm.customer.id,
                service_id=crm.service.id,
                subject="New",
                description="Details",
            ),
            test_user,
        )
    await crm.services.ticket.update(
        crm.ticket.id,
        TicketUpdate(description="Existing association survives"),
        test_user,
    )
    crm.outsider.is_active = False
    await db_session.commit()
    with pytest.raises(CRMInvalidOperation):
        await crm.services.ticket.update(
            crm.ticket.id, TicketUpdate(assigned_to_id=crm.outsider.id), test_user
        )
    with pytest.raises(CRMAccessDenied):
        await ListServicesUseCase(services).execute(ServiceCriteria(), crm.outsider)


async def test_archive_preserves_history_and_blocks_new_resources(crm, test_user):
    await crm.services.customer.archive(crm.customer.id, test_user)
    assert (
        await crm.services.customer.get_all(
            CustomerFilters(status=CustomerStatus.INACTIVE), test_user
        )
    ).total == 1
    assert (
        await crm.services.ticket.get_by_id(crm.ticket.id, test_user)
    ).id == crm.ticket.id
    assert (
        await crm.services.comment.get_all(TicketCommentFilters(), test_user)
    ).total == 1
    assert (
        await crm.services.interaction.get_all(InteractionFilters(), test_user)
    ).total == 1
    with pytest.raises(CRMConflict):
        await crm.services.contact.create(
            ContactCreate(customer_id=crm.customer.id, firstname="New"), test_user
        )


@pytest.mark.parametrize("resource", ["customer", "contact", "service", "ticket"])
async def test_hard_delete_referenced_records_is_restricted(crm, db_session, resource):
    record = getattr(crm, resource)
    record_id = record.id
    model = {
        "customer": Customer,
        "contact": Contact,
        "service": Service,
        "ticket": Ticket,
    }[resource]
    with pytest.raises(IntegrityError):
        await db_session.execute(delete(model).where(model.id == record_id))
        await db_session.commit()
    await db_session.rollback()
    assert await db_session.get(model, record_id) is not None


async def test_user_delete_returns_conflict_and_preserves_history(
    crm, test_user, db_session
):
    user_id, ticket_id = test_user.id, crm.ticket.id
    with pytest.raises(UserHasHistory):
        await DeleteUserUseCase(SQLAlchemyUserRepository(db_session)).execute(user_id)
    assert await db_session.get(Ticket, ticket_id) is not None
    assert await db_session.get(User, user_id) is not None


async def test_filters_pagination_are_deterministic_and_scoped(
    crm, test_user, admin_user
):
    for name in ("B", "C", "D"):
        await crm.services.customer.create(
            CustomerCreate(name=name, customer_type="PERSON"), test_user
        )
    await crm.services.customer.create(
        CustomerCreate(name="Hidden", customer_type="PERSON"), crm.outsider
    )
    first = await crm.services.customer.get_all(CustomerFilters(limit=2), test_user)
    second = await crm.services.customer.get_all(
        CustomerFilters(limit=2, offset=2), test_user
    )
    assert first.total == second.total == 4
    assert len({row.id for row in first.items + second.items}) == 4
    assert (
        await crm.services.customer.get_all(CustomerFilters(limit=2), test_user)
    ).items == first.items
    assert (
        await crm.services.customer.get_all(CustomerFilters(search="Hidden"), test_user)
    ).total == 0
    assert (
        await crm.services.customer.get_all(
            CustomerFilters(assigned_to_id=crm.outsider.id), test_user
        )
    ).total == 0
    assert (
        await crm.services.customer.get_all(CustomerFilters(search="ACME"), admin_user)
    ).total == 1
    assert (
        await crm.services.ticket.get_all(
            TicketFilters(
                customer_id=crm.customer.id,
                priority="NORMAL",
                status="OPEN",
                assigned_to_id=test_user.id,
            ),
            test_user,
        )
    ).total == 1
    assert (
        await crm.services.ticket.get_all(TicketFilters(priority="URGENT"), test_user)
    ).total == 0
    assert (
        await crm.services.interaction.get_all(
            InteractionFilters(occurred_from=datetime.now(UTC) + timedelta(days=1)),
            test_user,
        )
    ).total == 0
    assert (
        await crm.services.appointment.get_all(
            AppointmentFilters(starts_until=datetime.now(UTC) - timedelta(days=1)),
            test_user,
        )
    ).total == 0


async def test_missing_records_and_storage_errors_are_not_duplicates(
    crm, test_user, monkeypatch
):
    with pytest.raises(CRMRecordNotFound):
        await crm.services.ticket.get_by_id(uuid4(), test_user)
    with pytest.raises(CRMRecordNotFound):
        await crm.services.ticket.update(
            crm.ticket.id, TicketUpdate(service_id=uuid4()), test_user
        )
    error = OperationalError("statement", {}, RuntimeError("connection lost"))
    monkeypatch.setattr(
        crm.services.customer.repo, "create", AsyncMock(side_effect=error)
    )
    with pytest.raises(OperationalError):
        await crm.services.customer.create(
            CustomerCreate(name="Fail", customer_type="PERSON"), test_user
        )


@pytest.mark.parametrize("literal", ["%", "_", "\\"])
async def test_search_keeps_wildcards_literal_and_respects_customer_access(
    crm, test_user, literal
):
    service = crm.services.customer
    visible = await service.create(
        CustomerCreate(name=f"Prefix{literal}Suffix", customer_type="COMPANY"),
        test_user,
    )
    await service.create(
        CustomerCreate(name="PrefixXSuffix", customer_type="COMPANY"), test_user
    )
    await service.create(
        CustomerCreate(name=f"Hidden{literal}Suffix", customer_type="COMPANY"),
        crm.outsider,
    )

    result = await service.get_all(CustomerFilters(search=literal, limit=1), test_user)

    assert result.total == 1
    assert [customer.id for customer in result.items] == [visible.id]
