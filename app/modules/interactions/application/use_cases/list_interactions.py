from collections.abc import Sequence

from app.modules.interactions.domain.entities.interaction import Interaction
from app.modules.interactions.domain.repositories.interaction_repository import (
    InteractionCriteria,
    InteractionRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope


class ListInteractionsUseCase:
    def __init__(self, interactions: InteractionRepository) -> None:
        self.interactions = interactions

    async def execute(
        self, criteria: InteractionCriteria, actor: User
    ) -> tuple[Sequence[Interaction], int]:
        return await self.interactions.get_all(
            criteria, owner_id=customer_owner_scope(actor)
        )
