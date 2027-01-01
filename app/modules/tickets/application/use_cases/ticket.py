from datetime import datetime
from uuid import UUID

from fastapi import HTTPException

from app.modules.tickets.application.dto.ticket import (
    TicketCreate,
    TicketResponse,
    TicketUpdate,
)
from app.modules.tickets.domain.enums import TicketStatus
from app.modules.tickets.infrastructure.persistence.models.ticket import Ticket
from app.modules.users.infrastructure.persistence.models.user_model import User
from app.shared.crm.application.ports.crm_store import CRMStore
from app.shared.crm.application.use_cases.crm_base import CRMService
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.infrastructure.persistence.models.crm_base import utcnow

TICKET_TRANSITIONS = {
    TicketStatus.OPEN: {
        TicketStatus.IN_PROGRESS,
        TicketStatus.WAITING_CUSTOMER,
        TicketStatus.RESOLVED,
    },
    TicketStatus.IN_PROGRESS: {TicketStatus.WAITING_CUSTOMER, TicketStatus.RESOLVED},
    TicketStatus.WAITING_CUSTOMER: {TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED},
    TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.OPEN},
    TicketStatus.CLOSED: {TicketStatus.OPEN},
}


class TicketService(CRMService[Ticket]):
    response_schema = TicketResponse

    def __init__(self, repo: CRMStore[Ticket], relations: CRMRelations) -> None:
        super().__init__(repo)
        self.relations = relations

    async def create(self, data: TicketCreate, actor: User) -> Ticket:
        values = data.model_dump()
        await self.relations.validate_links(values, actor)
        return await self._create_record(Ticket(**values, created_by_id=actor.id))

    async def update(self, record_id: UUID, data: TicketUpdate, actor: User) -> Ticket:
        record = await self.get_by_id(record_id, actor)
        values = data.model_dump(exclude_unset=True)
        await self.relations.validate_links(values, actor, record)
        target_status = values.get("status", record.status)
        values.update(self._transition_timestamps(record.status, target_status))
        return await self._update_record(record, values)

    @staticmethod
    def _transition_timestamps(
        current: TicketStatus, target: TicketStatus
    ) -> dict[str, datetime | None]:
        if target == current:
            return {}
        if target not in TICKET_TRANSITIONS[current]:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot transition from {current.value} to {target.value}",
            )
        if target == TicketStatus.RESOLVED:
            return {"resolved_at": utcnow(), "closed_at": None}
        if target == TicketStatus.CLOSED:
            return {"closed_at": utcnow()}
        return {"resolved_at": None, "closed_at": None}
