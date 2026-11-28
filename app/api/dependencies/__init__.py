"""Public dependency exports; implementations are grouped by responsibility."""

from app.api.dependencies.authentication import (
    ActiveUser as ActiveUser,
)
from app.api.dependencies.authentication import (
    RoleChecker as RoleChecker,
)
from app.api.dependencies.authentication import (
    get_current_active_user as get_current_active_user,
)
from app.api.dependencies.authentication import (
    get_current_user as get_current_user,
)
from app.api.dependencies.authentication import (
    oauth_scheme as oauth_scheme,
)
from app.api.dependencies.authentication import (
    require_role as require_role,
)
from app.api.dependencies.repositories import (
    get_appointment_repository as get_appointment_repository,
)
from app.api.dependencies.repositories import (
    get_contact_repository as get_contact_repository,
)
from app.api.dependencies.repositories import (
    get_customer_repository as get_customer_repository,
)
from app.api.dependencies.repositories import (
    get_interaction_repository as get_interaction_repository,
)
from app.api.dependencies.repositories import (
    get_service_repository as get_service_repository,
)
from app.api.dependencies.repositories import (
    get_ticket_comment_repository as get_ticket_comment_repository,
)
from app.api.dependencies.repositories import (
    get_ticket_repository as get_ticket_repository,
)
from app.api.dependencies.repositories import (
    get_user_repository as get_user_repository,
)
from app.api.dependencies.services import (
    get_appointment_service as get_appointment_service,
)
from app.api.dependencies.services import (
    get_contact_service as get_contact_service,
)
from app.api.dependencies.services import (
    get_crm_relations as get_crm_relations,
)
from app.api.dependencies.services import (
    get_customer_service as get_customer_service,
)
from app.api.dependencies.services import (
    get_interaction_service as get_interaction_service,
)
from app.api.dependencies.services import (
    get_service_catalog_service as get_service_catalog_service,
)
from app.api.dependencies.services import (
    get_ticket_comment_service as get_ticket_comment_service,
)
from app.api.dependencies.services import (
    get_ticket_service as get_ticket_service,
)
from app.api.dependencies.services import (
    get_user_service as get_user_service,
)
from app.modules.auth.presentation.http.dependencies import (
    get_auth_service as get_auth_service,
)
from app.modules.auth.presentation.http.dependencies import (
    get_refresh_token_repository as get_refresh_token_repository,
)
from app.core.database import get_async_db as get_async_db
