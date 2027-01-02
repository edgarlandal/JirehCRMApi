from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateTicketComment:
    ticket_id: UUID
    body: str
    is_internal: bool = True


class TicketCommentChanges(TypedDict, total=False):
    """Solo los campos enviados: omitir conserva el valor."""

    body: str
    is_internal: bool
