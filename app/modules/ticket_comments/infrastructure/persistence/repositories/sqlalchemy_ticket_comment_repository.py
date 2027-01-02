from uuid import UUID

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ticket_comments.domain.entities.ticket_comment import TicketComment
from app.modules.ticket_comments.infrastructure.persistence.mappers.ticket_comment_mapper import (
    to_domain,
    to_new_model,
)
from app.modules.ticket_comments.infrastructure.persistence.models.ticket_comment import (
    TicketComment as TicketCommentModel,
)
from app.modules.ticket_comments.infrastructure.persistence.queries.owner_scope import (
    limit_to_owner,
)
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)
from app.shared.crm.infrastructure.persistence.repositories.mapped_crm_repository import (
    MappedCRMRepository,
)


class _TicketCommentRecords(CRMRepository[TicketCommentModel]):
    def _apply_owner_scope(self, query: Select, owner_id: UUID) -> Select:
        return limit_to_owner(query, owner_id)


class SQLAlchemyTicketCommentRepository(
    MappedCRMRepository[TicketComment, TicketCommentModel]
):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(
            _TicketCommentRecords(TicketCommentModel, db), to_domain, to_new_model
        )
