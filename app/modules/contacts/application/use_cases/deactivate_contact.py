from uuid import UUID

from app.modules.contacts.application.dto.contact import ContactChanges
from app.modules.contacts.application.use_cases.update_contact import (
    UpdateContactUseCase,
)
from app.modules.contacts.domain.entities.contact import Contact
from app.modules.contacts.domain.repositories.contact_repository import (
    ContactRepository,
)
from app.modules.users.domain.entities.user import User


class DeactivateContactUseCase:
    def __init__(self, contacts: ContactRepository) -> None:
        self.contacts = contacts

    async def execute(self, contact_id: UUID, actor: User) -> Contact:
        return await UpdateContactUseCase(self.contacts).execute(
            contact_id, ContactChanges(is_active=False), actor
        )
