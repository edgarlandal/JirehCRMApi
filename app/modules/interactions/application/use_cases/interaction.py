from uuid import UUID

from app.modules.interactions.application.dto.interaction import (
    InteractionCreate,
    InteractionResponse,
    InteractionUpdate,
)
from app.modules.interactions.infrastructure.persistence.models.interaction import (
    Interaction,
)
from app.modules.users.infrastructure.persistence.models.user_model import User
from app.shared.crm.application.ports.crm_store import CRMStore
from app.shared.crm.application.use_cases.crm_base import CRMService
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class InteractionService(CRMService[Interaction]):
    response_schema = InteractionResponse

    def __init__(self, repo: CRMStore[Interaction], relations: CRMRelations) -> None:
        super().__init__(repo)
        self.relations = relations

    async def create(self, data: InteractionCreate, actor: User) -> Interaction:
        values = data.model_dump()
        await self.relations.validate_links(values, actor)
        return await self._create_record(Interaction(**values, created_by_id=actor.id))

    async def update(
        self, record_id: UUID, data: InteractionUpdate, actor: User
    ) -> Interaction:
        record = await self.get_by_id(record_id, actor)
        values = data.model_dump(exclude_unset=True)
        await self.relations.validate_links(values, actor, record)
        return await self._update_record(record, values)
