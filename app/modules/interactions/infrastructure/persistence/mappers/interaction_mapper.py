from app.modules.interactions.domain.entities.interaction import Interaction
from app.modules.interactions.infrastructure.persistence.models.interaction import (
    Interaction as InteractionModel,
)


def to_domain(model: InteractionModel) -> Interaction:
    return Interaction(
        id=model.id,
        customer_id=model.customer_id,
        contact_id=model.contact_id,
        created_by_id=model.created_by_id,
        channel=model.channel,
        summary=model.summary,
        occurred_at=model.occurred_at,
        created_at=model.created_at,
        updated_at=model.updated_at,
        customer_name=model.customer_name,
        contact_name=model.contact_name,
        created_by_name=model.created_by_name,
    )


def to_new_model(interaction: Interaction) -> InteractionModel:
    """El identificador y las fechas de registro los asigna el modelo."""
    return InteractionModel(
        customer_id=interaction.customer_id,
        contact_id=interaction.contact_id,
        created_by_id=interaction.created_by_id,
        channel=interaction.channel,
        summary=interaction.summary,
        occurred_at=interaction.occurred_at,
    )
