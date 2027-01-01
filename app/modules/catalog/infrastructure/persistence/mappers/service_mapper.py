from app.modules.catalog.domain.entities.service import Service
from app.modules.catalog.infrastructure.persistence.models.service import (
    Service as ServiceModel,
)


def to_domain(model: ServiceModel) -> Service:
    return Service(
        id=model.id,
        name=model.name,
        description=model.description,
        category=model.category,
        is_active=model.is_active,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def to_new_model(service: Service) -> ServiceModel:
    """El identificador y las fechas los asigna el modelo."""
    return ServiceModel(
        name=service.name,
        description=service.description,
        category=service.category,
        is_active=service.is_active,
    )
