from app.modules.interactions.application.dto.interaction import CreateInteraction
from app.modules.interactions.domain.entities.interaction import Interaction
from app.modules.interactions.domain.repositories.interaction_repository import (
    InteractionRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class CreateInteractionUseCase:
    def __init__(
        self, interactions: InteractionRepository, relations: CRMRelations
    ) -> None:
        self.interactions = interactions
        self.relations = relations

    async def execute(self, data: CreateInteraction, actor: User) -> Interaction:
        await self.relations.validate_links(
            {"customer_id": data.customer_id, "contact_id": data.contact_id}, actor
        )
        return await self.interactions.create(
            Interaction(
                id=None,  # Lo asigna el adaptador de persistencia.
                customer_id=data.customer_id,
                contact_id=data.contact_id,
                created_by_id=actor.id,
                channel=data.channel,
                summary=data.summary,
                occurred_at=data.occurred_at,
                created_at=None,
                updated_at=None,
            )
        )
