from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.contacts.domain.repositories.contact_repository import (
    ContactRepository,
)
from app.modules.contacts.infrastructure.persistence.repositories.sqlalchemy_contact_repository import (
    SQLAlchemyContactRepository,
)


def get_contact_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> ContactRepository:
    return SQLAlchemyContactRepository(db)
