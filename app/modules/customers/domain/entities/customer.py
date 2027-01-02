from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.customers.domain.enums import CustomerStatus, CustomerType


@dataclass
class Customer:
    id: UUID | None
    name: str
    customer_type: CustomerType
    status: CustomerStatus
    tax_id: str | None
    notes: str | None
    assigned_to_id: UUID | None
    created_by_id: UUID
    created_at: datetime | None
    updated_at: datetime | None
    # Solo de lectura: lo calcula la persistencia a partir de assigned_to_id.
    assigned_to_name: str | None = None
