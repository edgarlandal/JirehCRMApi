"""Contrato de persistencia del catálogo de servicios."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.catalog.domain.entities.service import Service


@dataclass(frozen=True, slots=True, kw_only=True)
class ServiceCriteria:
    """Filtros y página del listado; un filtro en ``None`` no se aplica."""

    is_active: bool | None = None
    search: str | None = None
    created_from: datetime | None = None
    created_until: datetime | None = None
    limit: int = 20
    offset: int = 0


class ServiceRepository(Protocol):
    async def create(self, service: Service, /) -> Service: ...

    async def update(
        self,
        service_id: UUID,
        changes: Mapping[str, object],
        /,
        *,
        expected: Mapping[str, object] | None = None,
    ) -> Service | None:
        """Rechaza el cambio si algún valor guardado ya no es el de ``expected``."""
        ...

    async def get_by_id(self, service_id: UUID, /) -> Service | None: ...

    async def get_all(
        self, criteria: ServiceCriteria, /
    ) -> tuple[Sequence[Service], int]: ...
