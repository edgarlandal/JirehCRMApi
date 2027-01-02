"""Contrato de persistencia de contactos."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.contacts.domain.entities.contact import Contact


@dataclass(frozen=True, slots=True, kw_only=True)
class ContactCriteria:
    """Filtros y página del listado; un filtro en ``None`` no se aplica."""

    customer_id: UUID | None = None
    is_active: bool | None = None
    search: str | None = None
    created_from: datetime | None = None
    created_until: datetime | None = None
    limit: int = 20
    offset: int = 0


class ContactRepository(Protocol):
    """``owner_id`` limita a los clientes de un responsable; ``None`` no limita."""

    async def create(self, contact: Contact, /) -> Contact: ...

    async def update(
        self,
        contact_id: UUID,
        changes: Mapping[str, object],
        /,
        *,
        owner_id: UUID | None = None,
        expected: Mapping[str, object] | None = None,
    ) -> Contact | None:
        """Rechaza el cambio si algún valor guardado ya no es el de ``expected``."""
        ...

    async def get_by_id(
        self, contact_id: UUID, /, *, owner_id: UUID | None = None
    ) -> Contact | None: ...

    async def get_all(
        self, criteria: ContactCriteria, /, *, owner_id: UUID | None = None
    ) -> tuple[Sequence[Contact], int]: ...
