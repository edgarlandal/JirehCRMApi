from collections.abc import Mapping
from uuid import UUID

from app.modules.contacts.application.dto.contact import ContactChanges
from app.modules.contacts.domain.entities.contact import Contact
from app.modules.contacts.domain.exceptions import ContactNotFound
from app.modules.contacts.domain.repositories.contact_repository import (
    ContactRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class UpdateContactUseCase:
    def __init__(self, contacts: ContactRepository) -> None:
        self.contacts = contacts

    async def execute(
        self,
        contact_id: UUID,
        changes: ContactChanges,
        actor: User,
        expected: Mapping[str, object] | None = None,
    ) -> Contact:
        contact = await self.contacts.update(
            contact_id, changes, owner_id=customer_owner_scope(actor), expected=expected
        )
        if contact is None:
            raise ContactNotFound("Resource not found")
        return contact
