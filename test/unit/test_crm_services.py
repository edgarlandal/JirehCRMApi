"""Business behavior with injected storage doubles that expose no SQL session."""

from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.modules.customers.application.dto.customer import CreateCustomer
from app.modules.customers.application.use_cases.create_customer import (
    CreateCustomerUseCase,
)
from app.modules.customers.domain.enums import CustomerType
from app.modules.tickets.application.dto.ticket import CreateTicket
from app.modules.tickets.application.use_cases.create_ticket import CreateTicketUseCase
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.domain.exceptions import CRMConflict, CRMRecordNotFound
from app.shared.crm.infrastructure.persistence.integrity_errors import (
    integrity_conflict,
)


def employee() -> User:
    return User(
        id=uuid4(),
        email="employee@example.com",
        hashed_password="unused",
        firstname="Ana",
        lastname="Employee",
        role=UserRole.USER,
        is_active=True,
        is_verified=False,
        created_at=None,
        updated_at=None,
    )


def relations_with_readers(*, user: User) -> CRMRelations:
    return CRMRelations(
        customers=SimpleNamespace(get_by_id=AsyncMock(return_value=None)),
        contacts=SimpleNamespace(get_by_id=AsyncMock(return_value=None)),
        users=SimpleNamespace(get_by_id=AsyncMock(return_value=user)),
        catalog=SimpleNamespace(get_by_id=AsyncMock(return_value=None)),
    )


async def test_employee_creates_customer_with_injected_storage():
    actor = employee()
    repo = SimpleNamespace(create=AsyncMock(side_effect=lambda record: record))
    use_case = CreateCustomerUseCase(repo, relations_with_readers(user=actor))

    customer = await use_case.execute(
        CreateCustomer(
            name="ACME", customer_type=CustomerType.COMPANY, assigned_to_id=uuid4()
        ),
        actor,
    )

    assert customer.name == "ACME"
    assert customer.assigned_to_id == actor.id
    assert customer.created_by_id == actor.id
    repo.create.assert_awaited_once_with(customer)


async def test_inaccessible_customer_prevents_ticket_write():
    actor = employee()
    repo = SimpleNamespace(create=AsyncMock())
    relations = relations_with_readers(user=actor)
    use_case = CreateTicketUseCase(repo, relations)
    customer_id = uuid4()

    with pytest.raises(CRMRecordNotFound):
        await use_case.execute(
            CreateTicket(
                customer_id=customer_id, subject="Support", description="Offline"
            ),
            actor,
        )

    relations.customers.get_by_id.assert_awaited_once_with(
        customer_id, owner_id=actor.id
    )
    repo.create.assert_not_awaited()


@pytest.mark.parametrize(
    "driver_attribute, code",
    [("sqlstate", "23503"), ("sqlite_errorname", "SQLITE_CONSTRAINT_FOREIGNKEY")],
)
def test_foreign_key_conflict_has_same_response_across_drivers(driver_attribute, code):
    original = RuntimeError("referenced record")
    setattr(original, driver_attribute, code)
    storage_error = IntegrityError("statement", {}, original)

    with pytest.raises(CRMConflict) as error:
        integrity_conflict(storage_error)

    assert str(error.value) == "A referenced record changed or is still in use"
    assert error.value.__cause__ is storage_error


def test_unknown_integrity_failure_is_not_reported_as_business_conflict():
    storage_error = IntegrityError("statement", {}, RuntimeError("unknown failure"))

    with pytest.raises(IntegrityError) as error:
        integrity_conflict(storage_error)

    assert error.value is storage_error
