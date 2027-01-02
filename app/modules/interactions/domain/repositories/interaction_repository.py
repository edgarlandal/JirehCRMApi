"""Contrato de persistencia de interacciones."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.interactions.domain.entities.interaction import Interaction
from app.modules.interactions.domain.enums import InteractionChannel


@dataclass(frozen=True, slots=True, kw_only=True)
class InteractionCriteria:
    """Filtros y página del listado; un filtro en ``None`` no se aplica."""

    customer_id: UUID | None = None
    contact_id: UUID | None = None
    channel: InteractionChannel | None = None
    occurred_from: datetime | None = None
    occurred_until: datetime | None = None
    created_from: datetime | None = None
    created_until: datetime | None = None
    limit: int = 20
    offset: int = 0


class InteractionRepository(Protocol):
    """``owner_id`` limita a los clientes de un responsable; ``None`` no limita."""

    async def create(self, interaction: Interaction, /) -> Interaction: ...

    async def update(
        self,
        interaction_id: UUID,
        changes: Mapping[str, object],
        /,
        *,
        owner_id: UUID | None = None,
        expected: Mapping[str, object] | None = None,
    ) -> Interaction | None:
        """Rechaza el cambio si algún valor guardado ya no es el de ``expected``."""
        ...

    async def get_by_id(
        self, interaction_id: UUID, /, *, owner_id: UUID | None = None
    ) -> Interaction | None: ...

    async def get_all(
        self, criteria: InteractionCriteria, /, *, owner_id: UUID | None = None
    ) -> tuple[Sequence[Interaction], int]: ...
