from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from app.modules.customers.domain.enums import CustomerStatus, CustomerType
from app.shared.crm.presentation.http.schemas.crm_base import (
    Content,
    CRMFilters,
    CRMInput,
    CRMPatch,
    CRMResponse,
    Name,
)


class CustomerCreate(CRMInput):
    name: Name
    customer_type: CustomerType
    status: CustomerStatus = CustomerStatus.PROSPECT
    tax_id: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    notes: Content | None = None
    assigned_to_id: UUID | None = None


class CustomerUpdate(CRMPatch):
    nonnullable: ClassVar[set[str]] = {"name", "customer_type", "status"}
    name: Name | None = None
    customer_type: CustomerType | None = None
    status: CustomerStatus | None = None
    tax_id: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    notes: Content | None = None
    assigned_to_id: UUID | None = None


class CustomerResponse(CRMResponse):
    name: Name
    customer_type: CustomerType
    status: CustomerStatus
    tax_id: Annotated[str, Field(min_length=1, max_length=64)] | None
    notes: Content | None
    assigned_to_id: UUID | None
    assigned_to_name: str | None
    created_by_id: UUID


class CustomerFilters(CRMFilters):
    customer_type: CustomerType | None = None
    status: CustomerStatus | None = None
    assigned_to_id: UUID | None = None
    search: Annotated[str, Field(min_length=1, max_length=255)] | None = None
