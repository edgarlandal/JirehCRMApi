from app.modules.customers.domain.entities.customer import Customer
from app.modules.customers.infrastructure.persistence.models.customer import (
    Customer as CustomerModel,
)


def to_domain(model: CustomerModel) -> Customer:
    return Customer(
        id=model.id,
        name=model.name,
        customer_type=model.customer_type,
        status=model.status,
        tax_id=model.tax_id,
        notes=model.notes,
        assigned_to_id=model.assigned_to_id,
        created_by_id=model.created_by_id,
        created_at=model.created_at,
        updated_at=model.updated_at,
        assigned_to_name=model.assigned_to_name,
    )


def to_new_model(customer: Customer) -> CustomerModel:
    """El identificador y las fechas los asigna el modelo."""
    return CustomerModel(
        name=customer.name,
        customer_type=customer.customer_type,
        status=customer.status,
        tax_id=customer.tax_id,
        notes=customer.notes,
        assigned_to_id=customer.assigned_to_id,
        created_by_id=customer.created_by_id,
    )
