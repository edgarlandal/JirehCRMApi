"""Storage capabilities used by services, independent of SQLAlchemy sessions."""

from collections.abc import Mapping
from typing import Any, Protocol, TypeVar
from uuid import UUID

from app.shared.crm.application.queries import CRMFilters

Record = TypeVar("Record")
ReadRecord_co = TypeVar("ReadRecord_co", covariant=True)


class RecordReader(Protocol[ReadRecord_co]):
    async def get_by_id(self, record_id: UUID, /) -> ReadRecord_co | None: ...


class ScopedRecordReader(Protocol[ReadRecord_co]):
    async def get_by_id(
        self, record_id: UUID, *, owner_id: UUID | None = None
    ) -> ReadRecord_co | None: ...


class CRMStore(ScopedRecordReader[Record], Protocol[Record]):
    async def get_all(
        self, filters: CRMFilters, *, owner_id: UUID | None = None
    ) -> tuple[list[Record], int]: ...

    async def get_for_update(
        self,
        record_id: UUID,
        *,
        owner_id: UUID | None = None,
        expected: Mapping[str, object] | None = None,
    ) -> Record | None: ...

    async def create(self, record: Record) -> Record: ...

    async def update(self, record: Record, values: dict[str, Any]) -> Record: ...
