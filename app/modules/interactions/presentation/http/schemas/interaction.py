from datetime import datetime
from typing import ClassVar
from uuid import UUID

from app.modules.interactions.domain.enums import InteractionChannel
from app.shared.crm.presentation.http.schemas.crm_base import (
    Content,
    CRMFilters,
    CRMInput,
    CRMPatch,
    CRMResponse,
    UTCDateTime,
)


class InteractionCreate(CRMInput):
    customer_id: UUID
    contact_id: UUID | None = None
    channel: InteractionChannel
    summary: Content
    occurred_at: UTCDateTime


class InteractionUpdate(CRMPatch):
    nonnullable: ClassVar[set[str]] = {"channel", "summary", "occurred_at"}
    contact_id: UUID | None = None
    channel: InteractionChannel | None = None
    summary: Content | None = None
    occurred_at: UTCDateTime | None = None


class InteractionResponse(CRMResponse):
    customer_id: UUID
    contact_id: UUID | None
    created_by_id: UUID
    channel: InteractionChannel
    summary: Content
    occurred_at: datetime
    customer_name: str
    contact_name: str | None
    created_by_name: str


class InteractionFilters(CRMFilters):
    customer_id: UUID | None = None
    contact_id: UUID | None = None
    channel: InteractionChannel | None = None
    occurred_from: UTCDateTime | None = None
    occurred_until: UTCDateTime | None = None
