from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.interactions.domain.entities.interaction import Interaction
from app.modules.interactions.infrastructure.persistence.mappers.interaction_mapper import (
    to_domain,
    to_new_model,
)
from app.modules.interactions.infrastructure.persistence.models.interaction import (
    Interaction as InteractionModel,
)
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)
from app.shared.crm.infrastructure.persistence.repositories.mapped_crm_repository import (
    MappedCRMRepository,
)


class SQLAlchemyInteractionRepository(
    MappedCRMRepository[Interaction, InteractionModel]
):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(CRMRepository(InteractionModel, db), to_domain, to_new_model)
