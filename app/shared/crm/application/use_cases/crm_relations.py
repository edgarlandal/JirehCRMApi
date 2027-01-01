"""Validate links between CRM records using explicitly supplied readers."""

from typing import Any
from uuid import UUID

from fastapi import HTTPException, status

from app.modules.appointments.infrastructure.persistence.models.appointment import (
    Appointment,
)
from app.modules.catalog.infrastructure.persistence.models.service import Service
from app.modules.contacts.infrastructure.persistence.models.contact import Contact
from app.modules.customers.domain.enums import CustomerStatus
from app.modules.customers.infrastructure.persistence.models.customer import Customer
from app.modules.interactions.infrastructure.persistence.models.interaction import (
    Interaction,
)
from app.modules.tickets.infrastructure.persistence.models.ticket import Ticket
from app.modules.users.infrastructure.persistence.models.user_model import User
from app.shared.crm.application.ports.crm_store import RecordReader, ScopedRecordReader
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope

LinkedRecord = Appointment | Interaction | Ticket


class CRMRelations:
    def __init__(
        self,
        *,
        customers: ScopedRecordReader[Customer],
        contacts: ScopedRecordReader[Contact],
        users: RecordReader[User],
        catalog: ScopedRecordReader[Service],
    ) -> None:
        self.customers = customers
        self.contacts = contacts
        self.users = users
        self.catalog = catalog

    async def validate_assignee(self, user_id: UUID | None) -> None:
        if user_id is None:
            return
        user = await self.users.get_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Assigned user not found"
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Assigned user must be active",
            )

    async def validate_customer(
        self, customer_id: UUID, actor: User, *, creating: bool = False
    ) -> Customer:
        customer = await self.customers.get_by_id(
            customer_id, owner_id=customer_owner_scope(actor)
        )
        if customer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found"
            )
        if creating and customer.status == CustomerStatus.INACTIVE:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Reactivate the customer before adding resources",
            )
        return customer

    async def validate_contact(
        self,
        contact_id: UUID | None,
        customer_id: UUID,
        actor: User,
        *,
        previous_contact_id: UUID | None = None,
    ) -> None:
        if contact_id is None:
            return
        contact = await self.contacts.get_by_id(
            contact_id, owner_id=customer_owner_scope(actor)
        )
        if contact is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found"
            )
        if contact.customer_id != customer_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Contact must belong to this customer",
            )
        if not contact.is_active and contact_id != previous_contact_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="New associations require an active contact",
            )

    async def validate_service(
        self, service_id: UUID | None, *, previous_service_id: UUID | None = None
    ) -> None:
        if service_id is None:
            return
        service = await self.catalog.get_by_id(service_id)
        if service is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Service not found"
            )
        if not service.is_active and service_id != previous_service_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="New associations require an active service",
            )

    async def validate_links(
        self, values: dict[str, Any], actor: User, record: LinkedRecord | None = None
    ) -> None:
        customer_id = (
            record.customer_id if record is not None else values["customer_id"]
        )
        await self.validate_customer(customer_id, actor, creating=record is None)

        previous_contact_id = record.contact_id if record is not None else None
        await self.validate_contact(
            values.get("contact_id", previous_contact_id),
            customer_id,
            actor,
            previous_contact_id=previous_contact_id,
        )
        if "assigned_to_id" in values:
            await self.validate_assignee(values["assigned_to_id"])
        if "service_id" in values:
            previous_service_id = (
                record.service_id if isinstance(record, Ticket) else None
            )
            await self.validate_service(
                values["service_id"], previous_service_id=previous_service_id
            )
