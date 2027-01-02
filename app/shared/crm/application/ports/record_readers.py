"""Lectura de registros de otros módulos, sin conocer SQLAlchemy."""

from typing import Protocol, TypeVar
from uuid import UUID

ReadRecord_co = TypeVar("ReadRecord_co", covariant=True)


class RecordReader(Protocol[ReadRecord_co]):
    async def get_by_id(self, record_id: UUID, /) -> ReadRecord_co | None: ...


class ScopedRecordReader(Protocol[ReadRecord_co]):
    async def get_by_id(
        self, record_id: UUID, *, owner_id: UUID | None = None
    ) -> ReadRecord_co | None: ...
