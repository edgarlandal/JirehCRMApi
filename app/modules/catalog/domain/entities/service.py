from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Service:
    id: UUID | None
    name: str
    description: str | None
    category: str | None
    is_active: bool
    created_at: datetime | None
    updated_at: datetime | None
