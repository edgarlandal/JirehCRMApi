from uuid import UUID

from app.modules.contacts.domain.entities.contact import Contact
from app.modules.contacts.domain.exceptions import ContactNotFound
from app.modules.contacts.domain.repositories.contact_repository import (
    ContactRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class GetContactUseCase:
    def __init__(self, contacts: ContactRepository) -> None:
        self.contacts = contacts

    async def execute(self, contact_id: UUID, actor: User) -> Contact:
        contact = await self.contacts.get_by_id(
            contact_id, owner_id=customer_owner_scope(actor)
        )
        if contact is None:
            raise ContactNotFound("Resource not found")
        return contact
