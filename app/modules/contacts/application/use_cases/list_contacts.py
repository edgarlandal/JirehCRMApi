from collections.abc import Sequence

from app.modules.contacts.domain.entities.contact import Contact
from app.modules.contacts.domain.repositories.contact_repository import (
    ContactCriteria,
    ContactRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class ListContactsUseCase:
    def __init__(self, contacts: ContactRepository) -> None:
        self.contacts = contacts

    async def execute(
        self, criteria: ContactCriteria, actor: User
    ) -> tuple[Sequence[Contact], int]:
        return await self.contacts.get_all(
            criteria, owner_id=customer_owner_scope(actor)
        )
