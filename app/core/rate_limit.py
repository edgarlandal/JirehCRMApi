import os

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

redis_url = os.getenv("REDIS_URL", "memory://")

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=redis_url,
    storage_options={"socket_connect_timeout": 0.5, "socket_timeout": 0.5},
    default_limits=["100/minute"],
    # Sin Redis, cada worker sigue limitando por su cuenta en vez de responder 500.
    in_memory_fallback_enabled=True,
    # Por URL, cada identificador de una ruta tendría su propio cupo.
    key_style="endpoint",
)


def user_key(request: Request) -> str:
    """Agrupa por usuario; la ruta debe exigir `ActiveUser`, que guarda su id."""
    return str(request.state.user_id)


def enforce_default_limits(request: Request) -> None:
    """Aplica el límite general a las rutas sin límite propio.

    SlowAPIMiddleware no encuentra las rutas de un APIRouter en FastAPI 0.141 y las
    deja pasar. Es síncrona para que FastAPI consulte Redis fuera del event loop.
    """
    limiter._check_request_limit(request, request.scope["endpoint"], True)
