"""Registro de quién cambia al responsable de un recurso del CRM."""

from uuid import UUID

from loguru import logger

from app.modules.users.domain.entities.user import User


def log_reassignment(
    resource: str,
    record_id: UUID | None,
    *,
    previous_id: UUID | None,
    current_id: UUID | None,
    actor: User,
) -> None:
    """Solo identificadores, sin datos personales; sin cambio no registra nada."""
    if current_id == previous_id:
        return
    logger.info(
        f"{resource}_reassigned",
        event=f"crm.{resource}_reassigned",
        actor_id=str(actor.id),
        **{f"{resource}_id": str(record_id)},
        previous_assigned_to_id=_as_text(previous_id),
        assigned_to_id=_as_text(current_id),
    )


def _as_text(user_id: UUID | None) -> str | None:
    """El log solo conserva tipos simples."""
    return str(user_id) if user_id is not None else None
