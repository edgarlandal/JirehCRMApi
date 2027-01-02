from app.core.logging_config import setup_logging

setup_logging()

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.routes import healthy
from app.core.config import settings
from app.core.error_handlers import register_exception_handler
from app.core.middleware import (
    LoggingAndCorrelationMiddleware,
    SecurityHeadersMiddleware,
    UnexpectedErrorMiddleware,
)
from app.core.rate_limit import enforce_default_limits, limiter
from app.modules.appointments.presentation.http.routes.appointments import (
    router as appointments_router,
)
from app.modules.auth.presentation.http.error_handlers import (
    register_auth_error_handlers,
)
from app.modules.auth.presentation.http.routes.auth import router as auth_router
from app.modules.catalog.presentation.http.routes.services import (
    router as catalog_router,
)
from app.modules.contacts.presentation.http.routes.contacts import (
    router as contacts_router,
)
from app.modules.customers.presentation.http.routes.customers import (
    router as customers_router,
)
from app.modules.interactions.presentation.http.routes.interactions import (
    router as interactions_router,
)
from app.modules.ticket_comments.presentation.http.routes.ticket_comments import (
    router as ticket_comments_router,
)
from app.modules.tickets.presentation.http.routes.tickets import (
    router as tickets_router,
)
from app.modules.users.presentation.http.routes import admin
from app.modules.users.presentation.http.routes.users import router as users_router
from app.shared.crm.presentation.http.error_handlers import register_crm_error_handlers


class LoggedFastAPI(FastAPI):
    def build_middleware_stack(self):
        return LoggingAndCorrelationMiddleware(super().build_middleware_stack())


def create_app():
    app = LoggedFastAPI(title=settings.PROJECT_NAME)

    # El primero en añadirse es el más interno: debe quedar dentro de CORS.
    app.add_middleware(UnexpectedErrorMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "Accept",
            "X-Requested-With",
            "X-Request-ID",
        ],
        expose_headers=["Content-Disposition", "X-Request-ID"],
    )

    app.add_middleware(SecurityHeadersMiddleware)

    app.state.limiter = limiter

    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    register_exception_handler(app)
    register_auth_error_handlers(app)
    register_crm_error_handlers(app)

    api_router = APIRouter(
        prefix="/api/v1", dependencies=[Depends(enforce_default_limits)]
    )

    api_router.include_router(healthy.router)
    api_router.include_router(auth_router)
    api_router.include_router(admin.router)
    api_router.include_router(users_router)
    api_router.include_router(customers_router)
    api_router.include_router(contacts_router)
    api_router.include_router(catalog_router)
    api_router.include_router(interactions_router)
    api_router.include_router(appointments_router)
    api_router.include_router(tickets_router)
    api_router.include_router(ticket_comments_router)
    app.include_router(api_router)

    return app


app = create_app()
