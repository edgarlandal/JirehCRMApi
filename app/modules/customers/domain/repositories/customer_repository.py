"""Contrato de persistencia de clientes."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.customers.domain.entities.customer import Customer
from app.modules.customers.domain.enums import CustomerStatus, CustomerType


@dataclass(frozen=True, slots=True, kw_only=True)
class CustomerCriteria:
    """Filtros y página del listado; un filtro en ``None`` no se aplica."""

    customer_type: CustomerType | None = None
    status: CustomerStatus | None = None
    assigned_to_id: UUID | None = None
    search: str | None = None
    created_from: datetime | None = None
    created_until: datetime | None = None
    limit: int = 20
    offset: int = 0


class CustomerRepository(Protocol):
    """``owner_id`` limita a los clientes de un responsable; ``None`` no limita."""

    async def create(self, customer: Customer, /) -> Customer: ...

    async def update(
        self,
        customer_id: UUID,
        changes: Mapping[str, object],
        /,
        *,
        owner_id: UUID | None = None,
        expected: Mapping[str, object] | None = None,
    ) -> Customer | None:
        """Rechaza el cambio si algún valor guardado ya no es el de ``expected``."""
        ...

    async def get_by_id(
        self, customer_id: UUID, /, *, owner_id: UUID | None = None
    ) -> Customer | None: ...

    async def get_all(
        self, criteria: CustomerCriteria, /, *, owner_id: UUID | None = None
    ) -> tuple[Sequence[Customer], int]: ...
