"""Contrato de persistencia de comentarios de tickets."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.ticket_comments.domain.entities.ticket_comment import TicketComment


@dataclass(frozen=True, slots=True, kw_only=True)
class TicketCommentCriteria:
    """Filtros y página del listado; un filtro en ``None`` no se aplica."""

    ticket_id: UUID | None = None
    created_from: datetime | None = None
    created_until: datetime | None = None
    limit: int = 20
    offset: int = 0


class TicketCommentRepository(Protocol):
    """``owner_id`` limita a los clientes de un responsable; ``None`` no limita."""

    async def create(self, comment: TicketComment, /) -> TicketComment: ...

    async def update(
        self,
        comment_id: UUID,
        changes: Mapping[str, object],
        /,
        *,
        owner_id: UUID | None = None,
        expected: Mapping[str, object] | None = None,
    ) -> TicketComment | None:
        """Rechaza el cambio si algún valor guardado ya no es el de ``expected``."""
        ...

    async def get_by_id(
        self, comment_id: UUID, /, *, owner_id: UUID | None = None
    ) -> TicketComment | None: ...

    async def get_all(
        self, criteria: TicketCommentCriteria, /, *, owner_id: UUID | None = None
    ) -> tuple[Sequence[TicketComment], int]: ...
