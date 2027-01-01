"""Authorization shared by CRM services and relationship validation."""

from uuid import UUID

from fastapi import HTTPException, status

from app.modules.users.infrastructure.persistence.models.user_model import (
    User,
    UserRole,
)


def customer_owner_scope(actor: User, *, catalog: bool = False) -> UUID | None:
    """None grants global scope; an employee ID restricts queries to their clients."""
    if not actor.is_active or actor.role not in (UserRole.ADMIN, UserRole.USER):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An active CRM user is required",
        )
    if actor.role == UserRole.ADMIN or catalog:
        return None
    return actor.id


def require_administrator(actor: User) -> None:
    customer_owner_scope(actor)
    if actor.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is required",
        )
