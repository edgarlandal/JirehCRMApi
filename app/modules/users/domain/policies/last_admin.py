from uuid import UUID

from app.modules.users.domain.exceptions import LastActiveAdmin


def ensure_active_admin_remains(active_admin_ids: set[UUID], removed_id: UUID) -> None:
    """Impide que el sistema se quede sin nadie que pueda administrarlo."""
    if active_admin_ids == {removed_id}:
        raise LastActiveAdmin("At least one active administrator must remain")
