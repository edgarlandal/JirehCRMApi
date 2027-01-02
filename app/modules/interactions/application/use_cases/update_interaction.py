from collections.abc import Mapping
from uuid import UUID

from app.modules.interactions.application.dto.interaction import InteractionChanges
from app.modules.interactions.application.use_cases.get_interaction import (
    GetInteractionUseCase,
)
from app.modules.interactions.domain.entities.interaction import Interaction
from app.modules.interactions.domain.exceptions import InteractionNotFound
from app.modules.interactions.domain.repositories.interaction_repository import (
    InteractionRepository,
)
from app.modules.users.domain.entities.user import User
from app.shared.crm.application.use_cases.crm_access import customer_owner_scope
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.domain.policies.unmodified import ensure_unmodified


class UpdateInteractionUseCase:
    def __init__(
        self, interactions: InteractionRepository, relations: CRMRelations
    ) -> None:
        self.interactions = interactions
        self.relations = relations

    async def execute(
        self,
        interaction_id: UUID,
        changes: InteractionChanges,
        actor: User,
        expected: Mapping[str, object] | None = None,
    ) -> Interaction:
        previous = await GetInteractionUseCase(self.interactions).execute(
            interaction_id, actor
        )
        ensure_unmodified(previous, expected)
        await self.relations.validate_links(changes, actor, previous)
        updated = await self.interactions.update(
            interaction_id,
            changes,
            owner_id=customer_owner_scope(actor),
            expected=expected,
        )
        if updated is None:
            raise InteractionNotFound("Resource not found")
        return updated
