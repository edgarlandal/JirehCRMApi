from app.modules.contacts.domain.entities.contact import Contact
from app.modules.contacts.infrastructure.persistence.models.contact import (
    Contact as ContactModel,
)


def to_domain(model: ContactModel) -> Contact:
    return Contact(
        id=model.id,
        customer_id=model.customer_id,
        firstname=model.firstname,
        lastname=model.lastname,
        email=model.email,
        phone=model.phone,
        position=model.position,
        is_active=model.is_active,
        created_at=model.created_at,
        updated_at=model.updated_at,
        customer_name=model.customer_name,
    )


def to_new_model(contact: Contact) -> ContactModel:
    """El identificador y las fechas los asigna el modelo."""
    return ContactModel(
        customer_id=contact.customer_id,
        firstname=contact.firstname,
        lastname=contact.lastname,
        email=contact.email,
        phone=contact.phone,
        position=contact.position,
        is_active=contact.is_active,
    )
