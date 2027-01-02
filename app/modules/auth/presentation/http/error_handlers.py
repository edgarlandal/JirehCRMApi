from functools import partial

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.modules.auth.domain.exceptions import (
    AuthError,
    InactiveAccount,
    IncorrectCurrentPassword,
    InvalidCredentials,
    InvalidToken,
    PasswordUnchanged,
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
# Con el formato de los errores de validación, para que el cliente señale el campo.
FIELD_BY_ERROR: dict[type[AuthError], str] = {
    IncorrectCurrentPassword: "current_password",
    PasswordUnchanged: "new_password",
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


async def _field_error_response(
    field: str, _request: Request, exc: AuthError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "error": "Validation Error",
            "details": [{"field": f"body -> {field}", "message": str(exc)}],
        },
    )


def register_auth_error_handlers(app: FastAPI) -> None:
    for error, (status_code, headers) in RESPONSE_BY_ERROR.items():
        app.add_exception_handler(
            error, partial(_auth_error_response, status_code, headers)
        )
    for error, field in FIELD_BY_ERROR.items():
        app.add_exception_handler(error, partial(_field_error_response, field))
