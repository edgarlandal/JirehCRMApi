from functools import partial

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.modules.auth.domain.exceptions import (
    AuthError,
    InactiveAccount,
    InvalidCredentials,
    InvalidToken,
    SessionRejected,
    UnknownSession,
)

CHALLENGE = {"WWW-Authenticate": "Bearer"}
RESPONSE_BY_ERROR: dict[type[AuthError], tuple[int, dict[str, str] | None]] = {
    InvalidCredentials: (status.HTTP_400_BAD_REQUEST, CHALLENGE),
    InactiveAccount: (status.HTTP_400_BAD_REQUEST, None),
    InvalidToken: (status.HTTP_401_UNAUTHORIZED, CHALLENGE),
    SessionRejected: (status.HTTP_401_UNAUTHORIZED, None),
    UnknownSession: (status.HTTP_400_BAD_REQUEST, None),
}


async def _auth_error_response(
    status_code: int,
    headers: dict[str, str] | None,
    _request: Request,
    exc: AuthError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content={"detail": str(exc)}, headers=headers
    )


def register_auth_error_handlers(app: FastAPI) -> None:
    for error, (status_code, headers) in RESPONSE_BY_ERROR.items():
        app.add_exception_handler(
            error, partial(_auth_error_response, status_code, headers)
        )
