from app.modules.ticket_comments.domain.entities.ticket_comment import TicketComment
from app.modules.ticket_comments.infrastructure.persistence.models.ticket_comment import (
    TicketComment as TicketCommentModel,
)


def to_domain(model: TicketCommentModel) -> TicketComment:
    return TicketComment(
        id=model.id,
        ticket_id=model.ticket_id,
        author_user_id=model.author_user_id,
        body=model.body,
        is_internal=model.is_internal,
        created_at=model.created_at,
        updated_at=model.updated_at,
        author_name=model.author_name,
    )


def to_new_model(comment: TicketComment) -> TicketCommentModel:
    """El identificador y las fechas de registro los asigna el modelo."""
    return TicketCommentModel(
        ticket_id=comment.ticket_id,
        author_user_id=comment.author_user_id,
        body=comment.body,
        is_internal=comment.is_internal,
    )
