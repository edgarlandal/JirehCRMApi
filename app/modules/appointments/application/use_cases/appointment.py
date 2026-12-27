from uuid import UUID

from fastapi import HTTPException

from app.modules.appointments.domain.datetime_utils import normalize_utc
from app.modules.appointments.application.dto.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentUpdate,
)
from app.modules.appointments.infrastructure.persistence.models.appointment import (
    Appointment,
)
from app.modules.users.infrastructure.persistence.models.user_model import User
from app.shared.crm.application.ports.crm_store import CRMStore
from app.shared.crm.application.use_cases.crm_base import CRMService
from app.shared.crm.application.use_cases.crm_relations import CRMRelations


class AppointmentService(CRMService[Appointment]):
    response_schema = AppointmentResponse

    def __init__(self, repo: CRMStore[Appointment], relations: CRMRelations) -> None:
        super().__init__(repo)
        self.relations = relations

    @staticmethod
    def serialize_url(values: dict) -> dict:
        if values.get("meeting_url") is not None:
            values["meeting_url"] = str(values["meeting_url"])
        return values

    async def create(self, data: AppointmentCreate, actor: User) -> Appointment:
        values = self.serialize_url(data.model_dump())
        await self.relations.validate_links(values, actor)
        return await self._create_record(Appointment(**values, created_by_id=actor.id))

    async def update(
        self, record_id: UUID, data: AppointmentUpdate, actor: User
    ) -> Appointment:
        record = await self.get_by_id(record_id, actor)
        values = self.serialize_url(data.model_dump(exclude_unset=True))
        starts_at = values.get("starts_at", record.starts_at)
        ends_at = values.get("ends_at", record.ends_at)
        if normalize_utc(ends_at) <= normalize_utc(starts_at):
            raise HTTPException(
                status_code=422, detail="ends_at must be after starts_at"
            )
        await self.relations.validate_links(values, actor, record)
        return await self._update_record(record, values)
