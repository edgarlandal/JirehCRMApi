from collections.abc import Callable, Mapping, Sequence
from uuid import UUID

from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
    ListCriteria,
)


class MappedCRMRepository[Entity, Model]:
    """Adapta un ``CRMRepository`` para recibir y devolver entidades de dominio."""

    def __init__(
        self,
        records: CRMRepository[Model],
        to_domain: Callable[[Model], Entity],
        to_new_model: Callable[[Entity], Model],
    ) -> None:
        self._records = records
        self._to_domain = to_domain
        self._to_new_model = to_new_model

    async def create(self, entity: Entity, /) -> Entity:
        return self._to_domain(await self._records.create(self._to_new_model(entity)))

    async def update(
        self,
        record_id: UUID,
        changes: Mapping[str, object],
        /,
        *,
        owner_id: UUID | None = None,
        expected: Mapping[str, object] | None = None,
    ) -> Entity | None:
        model = await self._records.get_for_update(
            record_id, owner_id=owner_id, expected=expected
        )
        if model is None:
            return None
        return self._to_domain(await self._records.update(model, changes))

    async def get_by_id(
        self, record_id: UUID, /, *, owner_id: UUID | None = None
    ) -> Entity | None:
        model = await self._records.get_by_id(record_id, owner_id=owner_id)
        return self._to_domain(model) if model is not None else None

    async def get_all(
        self, criteria: ListCriteria, /, *, owner_id: UUID | None = None
    ) -> tuple[Sequence[Entity], int]:
        models, total = await self._records.get_all(criteria, owner_id=owner_id)
        return [self._to_domain(model) for model in models], total
