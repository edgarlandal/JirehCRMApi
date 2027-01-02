from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.contacts.domain.entities.contact import Contact
from app.modules.contacts.infrastructure.persistence.mappers.contact_mapper import (
    to_domain,
    to_new_model,
)
from app.modules.contacts.infrastructure.persistence.models.contact import (
    Contact as ContactModel,
)
from app.shared.crm.infrastructure.persistence.repositories.crm_repository import (
    CRMRepository,
)
from app.shared.crm.infrastructure.persistence.repositories.mapped_crm_repository import (
    MappedCRMRepository,
)


class _ContactRecords(CRMRepository[ContactModel]):
    search_fields = ("firstname", "lastname", "email")


class SQLAlchemyContactRepository(MappedCRMRepository[Contact, ContactModel]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(_ContactRecords(ContactModel, db), to_domain, to_new_model)
