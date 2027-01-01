from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID

from app.modules.customers.domain.enums import CustomerStatus, CustomerType


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateCustomer:
    name: str
    customer_type: CustomerType
    status: CustomerStatus = CustomerStatus.PROSPECT
    tax_id: str | None = None
    notes: str | None = None
    assigned_to_id: UUID | None = None


class CustomerChanges(TypedDict, total=False):
    """Solo los campos enviados: omitir conserva el valor y ``None`` lo borra."""

    name: str
    customer_type: CustomerType
    status: CustomerStatus
    tax_id: str | None
    notes: str | None
    assigned_to_id: UUID | None
