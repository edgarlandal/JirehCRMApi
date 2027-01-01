"""Authorization shared by CRM services and relationship validation."""

from uuid import UUID

from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.shared.crm.domain.exceptions import CRMAccessDenied


def require_active_user(actor: User) -> None:
    if not actor.is_active or actor.role not in (UserRole.ADMIN, UserRole.USER):
        raise CRMAccessDenied("An active CRM user is required")


def customer_owner_scope(actor: User) -> UUID | None:
    """None grants global scope; an employee ID restricts queries to their clients."""
    require_active_user(actor)
    if actor.role == UserRole.ADMIN:
        return None
    return actor.id


def require_administrator(actor: User) -> None:
    require_active_user(actor)
    if actor.role != UserRole.ADMIN:
        raise CRMAccessDenied("Administrator access is required")
