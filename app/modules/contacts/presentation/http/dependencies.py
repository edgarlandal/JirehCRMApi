from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.contacts.application.use_cases.contact import ContactService
from app.modules.contacts.infrastructure.persistence.repositories.contact import (
    ContactRepository,
)
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations


def get_contact_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> ContactRepository:
    return ContactRepository(db=db)


def get_contact_service(
    repo: Annotated[ContactRepository, Depends(get_contact_repository)],
    relations: Annotated[CRMRelations, Depends(get_crm_relations)],
) -> ContactService:
    return ContactService(repo, relations)
