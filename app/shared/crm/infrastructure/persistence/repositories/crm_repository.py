from collections.abc import Mapping
from dataclasses import asdict
from datetime import timedelta
from typing import Any, ClassVar, Protocol
from uuid import UUID

from sqlalchemy import ColumnElement, Select, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.customers.infrastructure.persistence.models.customer import Customer
from app.shared.crm.application.queries import CRMFilters
from app.shared.crm.domain.exceptions import CRMRecordModified
from app.shared.crm.domain.policies.unmodified import ensure_unmodified
from app.shared.crm.infrastructure.persistence.integrity_errors import (
    integrity_conflict,
)
from app.shared.crm.infrastructure.persistence.models.crm_base import utcnow
from app.shared.crm.infrastructure.persistence.repositories.base_repository import (
    BaseRepository,
)

MAX_PAGE_SIZE = 100
NON_FILTERS = frozenset({"limit", "offset", "order_by", "order"})
DATE_FILTERS = {
    "created_from": ("created_at", True),
    "created_until": ("created_at", False),
    "occurred_from": ("occurred_at", True),
    "occurred_until": ("occurred_at", False),
    "starts_from": ("starts_at", True),
    "starts_until": ("starts_at", False),
}


class ListCriteria(Protocol):
    """Dataclass de dominio con los filtros de un listado y su página."""

    __dataclass_fields__: ClassVar[dict[str, Any]]

    @property
    def limit(self) -> int: ...

    @property
    def offset(self) -> int: ...


class CRMRepository[Record](BaseRepository[Record]):
    """Persistence only. The service supplies the authorized customer owner scope.

    Responses contain scalar fields; all ORM relationships use lazy='raise'.
    No implicit relationship IO is needed for response serialization.
    Like UserRepository, this layer owns commit/rollback for each mutation.
    """

    search_fields: tuple[str, ...] = ()

    def __init__(self, model: type[Record], db: AsyncSession):
        super().__init__(model, db)
        self.db = db

    def query(self, owner_id: UUID | None = None) -> Select:
        query = select(self.model)
        if owner_id is None:
            return query
        return self._apply_owner_scope(query, owner_id)

    def _apply_owner_scope(self, query: Select, owner_id: UUID) -> Select:
        """Default for resources linked directly to a customer; specialize as needed."""
        return query.join(Customer, self.model.customer_id == Customer.id).where(
            Customer.assigned_to_id == owner_id
        )

    async def get_by_id(
        self, record_id: UUID, *, owner_id: UUID | None = None
    ) -> Record | None:
        result = await self.db.execute(
            self.query(owner_id).where(self.model.id == record_id)
        )
        return result.scalar_one_or_none()

    async def get_for_update(
        self,
        record_id: UUID,
        *,
        owner_id: UUID | None = None,
        expected: Mapping[str, object] | None = None,
    ) -> Record | None:
        """Bloquea la fila hasta guardar y exige que conserve los valores esperados."""
        result = await self.db.execute(
            self.query(owner_id)
            .where(self.model.id == record_id)
            # Solo esta tabla, sin frenar altas que la referencien.
            .with_for_update(of=self.model, key_share=True)
            # La sesión ya puede tener una copia anterior al bloqueo.
            .execution_options(populate_existing=True)
        )
        record = result.scalar_one_or_none()
        if record is None:
            return None
        try:
            ensure_unmodified(record, expected)
        except CRMRecordModified:
            await self.db.rollback()
            raise
        return record

    async def get_all(
        self, filters: CRMFilters | ListCriteria, *, owner_id: UUID | None = None
    ) -> tuple[list[Record], int]:
        query = self._apply_filters(self.query(owner_id), filters)
        query = query.order_by(*self._ordering(filters))
        # Keep bounds even when a caller bypasses schema validation.
        limit = min(max(filters.limit, 1), MAX_PAGE_SIZE)
        offset = max(filters.offset, 0)
        return await self.get_pagination(query, limit, offset)

    def _ordering(
        self, filters: CRMFilters | ListCriteria
    ) -> tuple[ColumnElement, ...]:
        """Más recientes primero; un recurso puede ofrecer otros órdenes."""
        return self.model.created_at.desc(), self.model.id.desc()

    def _apply_filters(
        self, query: Select, filters: CRMFilters | ListCriteria
    ) -> Select:
        # Los módulos migrados envían criterios de dominio; el resto, su schema.
        values = (
            filters.model_dump() if isinstance(filters, CRMFilters) else asdict(filters)
        )
        for name, value in values.items():
            if value is None or name in NON_FILTERS:
                continue
            if name == "search":
                query = self._apply_search(query, value)
            elif name in DATE_FILTERS:
                field, is_lower_bound = DATE_FILTERS[name]
                column = getattr(self.model, field)
                query = query.where(
                    column >= value if is_lower_bound else column <= value
                )
            else:
                query = query.where(getattr(self.model, name) == value)
        return query

    def _apply_search(self, query: Select, value: str) -> Select:
        # Escape LIKE wildcards so user input remains a literal substring.
        escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        conditions = (
            getattr(self.model, field).ilike(f"%{escaped}%", escape="\\")
            for field in self.search_fields
        )
        return query.where(or_(*conditions))

    async def create(self, record: Record) -> Record:
        return await self.save(record)

    async def save(self, record: Record) -> Record:
        try:
            self.db.add(record)
            await self.db.commit()
            await self.db.refresh(record)
            return record
        except IntegrityError as exc:
            await self.db.rollback()
            integrity_conflict(exc)
        except SQLAlchemyError:
            await self.db.rollback()
            raise

    async def update(self, record: Record, values: Mapping[str, Any]) -> Record:
        for name, value in values.items():
            setattr(record, name, value)
        if self.db.is_modified(record):
            # Dos ediciones en el mismo instante no pueden compartir versión.
            now = utcnow()
            if record.updated_at == now:
                now += timedelta(microseconds=1)
            record.updated_at = now
        return await self.save(record)
