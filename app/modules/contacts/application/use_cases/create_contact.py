from app.modules.contacts.application.dto.contact import CreateContact
from app.modules.contacts.domain.entities.contact import Contact
from app.modules.contacts.domain.repositories.contact_repository import (
    ContactRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class CreateContactUseCase:
    def __init__(self, contacts: ContactRepository, relations: CRMRelations) -> None:
        self.contacts = contacts
        self.relations = relations

    async def execute(self, data: CreateContact, actor: User) -> Contact:
        await self.relations.validate_customer(data.customer_id, actor, creating=True)
        return await self.contacts.create(
            Contact(
                id=None,  # Lo asigna el adaptador de persistencia.
                customer_id=data.customer_id,
                firstname=data.firstname,
                lastname=data.lastname,
                email=data.email,
                phone=data.phone,
                position=data.position,
                is_active=data.is_active,
                created_at=None,
                updated_at=None,
            )
        )
