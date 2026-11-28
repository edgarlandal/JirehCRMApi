from uuid import UUID

from app.modules.contacts.application.dto.contact import (
    ContactCreate,
    ContactResponse,
    ContactUpdate,
)
from app.modules.contacts.infrastructure.persistence.models.contact import Contact
from app.modules.users.infrastructure.persistence.models.user_model import User
from app.shared.crm.application.ports.crm_store import CRMStore
from app.shared.crm.application.use_cases.crm_base import CRMService
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class ContactService(CRMService[Contact]):
    response_schema = ContactResponse

    def __init__(self, repo: CRMStore[Contact], relations: CRMRelations) -> None:
        super().__init__(repo)
        self.relations = relations

    async def create(self, data: ContactCreate, actor: User) -> Contact:
        await self.relations.validate_customer(data.customer_id, actor, creating=True)
        return await self._create_record(Contact(**data.model_dump()))

    async def update(
        self, record_id: UUID, data: ContactUpdate, actor: User
    ) -> Contact:
        record = await self.get_by_id(record_id, actor)
        return await self._update_record(record, data.model_dump(exclude_unset=True))

    async def deactivate(self, record_id: UUID, actor: User) -> Contact:
        return await self.update(record_id, ContactUpdate(is_active=False), actor)
