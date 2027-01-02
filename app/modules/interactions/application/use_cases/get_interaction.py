from uuid import UUID

from app.modules.interactions.domain.entities.interaction import Interaction
from app.modules.interactions.domain.exceptions import InteractionNotFound
from app.modules.interactions.domain.repositories.interaction_repository import (
    InteractionRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class GetInteractionUseCase:
    def __init__(self, interactions: InteractionRepository) -> None:
        self.interactions = interactions

    async def execute(self, interaction_id: UUID, actor: User) -> Interaction:
        interaction = await self.interactions.get_by_id(
            interaction_id, owner_id=customer_owner_scope(actor)
        )
        if interaction is None:
            raise InteractionNotFound("Resource not found")
        return interaction
