from typing import Any, Generic, TypeVar
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.core.persistence_errors import integrity_conflict
from app.modules.users.infrastructure.persistence.models.user_model import User
from app.schemas.pagination import PaginateResponse
from app.shared.crm.application.dto.crm_base import CRMResponse
from app.shared.crm.application.ports.crm_store import CRMStore
from app.shared.crm.application.queries import CRMFilters
from app.shared.crm.application.use_cases.crm_access import (
    customer_owner_scope,
    require_administrator,
)

Record = TypeVar("Record")


class CRMService(Generic[Record]):
    """Common record operations; collaborators own storage and relationship rules."""

    response_schema: type[CRMResponse]
    catalog = False

    def __init__(self, repo: CRMStore[Record]) -> None:
        self.repo = repo

    def scope(self, actor: User) -> UUID | None:
        return customer_owner_scope(actor, catalog=self.catalog)

    def require_admin(self, actor: User) -> None:
        require_administrator(actor)

    async def get_by_id(self, record_id: UUID, actor: User) -> Record:
        record = await self.repo.get_by_id(record_id, owner_id=self.scope(actor))
        if record is None:
            # Same response for missing and inaccessible IDs.
            raise HTTPException(status_code=404, detail="Resource not found")
        return record

    async def get_all(self, filters: CRMFilters, actor: User) -> PaginateResponse:
        records, total = await self.repo.get_all(filters, owner_id=self.scope(actor))
        return PaginateResponse[self.response_schema](
            items=[self.response_schema.model_validate(row) for row in records],
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    async def _create_record(self, record: Record) -> Record:
        try:
            return await self.repo.create(record)
        except IntegrityError as exc:
            integrity_conflict(exc)

    async def _update_record(self, record: Record, values: dict[str, Any]) -> Record:
        try:
            return await self.repo.update(record, values)
        except IntegrityError as exc:
            integrity_conflict(exc)
