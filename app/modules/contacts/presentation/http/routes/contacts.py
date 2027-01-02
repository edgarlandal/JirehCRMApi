from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.auth.presentation.http.dependencies import ActiveUser
from app.modules.contacts.application.dto.contact import ContactChanges, CreateContact
from app.modules.contacts.application.use_cases.create_contact import (
    CreateContactUseCase,
)
from app.modules.contacts.application.use_cases.deactivate_contact import (
    DeactivateContactUseCase,
)
from app.modules.contacts.application.use_cases.get_contact import GetContactUseCase
from app.modules.contacts.application.use_cases.list_contacts import (
    ListContactsUseCase,
)
from app.modules.contacts.application.use_cases.update_contact import (
    UpdateContactUseCase,
)
from app.modules.contacts.domain.repositories.contact_repository import (
    ContactCriteria,
    ContactRepository,
)
from app.modules.contacts.presentation.http.dependencies import get_contact_repository
from app.modules.contacts.presentation.http.schemas.contact import (
    ContactCreate,
    ContactFilters,
    ContactResponse,
    ContactUpdate,
)
from app.schemas.pagination import PaginateResponse
from app.shared.crm.application.use_cases.crm_relations import CRMRelations
from app.shared.crm.presentation.http.dependencies import get_crm_relations

router = APIRouter(prefix="/contacts", tags=["Contact"])
Contacts = Annotated[ContactRepository, Depends(get_contact_repository)]
Relations = Annotated[CRMRelations, Depends(get_crm_relations)]


@router.post("", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(
    data: ContactCreate,
    actor: ActiveUser,
    contacts: Contacts,
    relations: Relations,
):
    return await CreateContactUseCase(contacts, relations).execute(
        CreateContact(**data.model_dump()), actor
    )


@router.get("", response_model=PaginateResponse[ContactResponse])
async def list_contacts(
    filters: Annotated[ContactFilters, Query()],
    actor: ActiveUser,
    contacts: Contacts,
):
    records, total = await ListContactsUseCase(contacts).execute(
        ContactCriteria(**filters.model_dump()), actor
    )
    return PaginateResponse[ContactResponse](
        items=[ContactResponse.model_validate(record) for record in records],
        total=total,
        limit=filters.limit,
        offset=filters.offset,
    )


@router.get("/{contact_id}", response_model=ContactResponse)
async def get_contact(contact_id: UUID, actor: ActiveUser, contacts: Contacts):
    return await GetContactUseCase(contacts).execute(contact_id, actor)


@router.patch("/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: UUID,
    data: ContactUpdate,
    actor: ActiveUser,
    contacts: Contacts,
):
    return await UpdateContactUseCase(contacts).execute(
        contact_id, ContactChanges(**data.model_dump(exclude_unset=True)), actor
    )


@router.post("/{contact_id}/deactivate", response_model=ContactResponse)
async def deactivate_contact(contact_id: UUID, actor: ActiveUser, contacts: Contacts):
    return await DeactivateContactUseCase(contacts).execute(contact_id, actor)
