import traceback
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from loguru import logger
from sqlalchemy.exc import SQLAlchemyError

APP_DIR = Path(__file__).resolve().parents[1]


def _app_location(exc: Exception) -> list[str]:
    """Ubica el fallo sin registrar el mensaje, que puede contener datos privados."""
    return [
        f"{path.relative_to(APP_DIR).as_posix()}:{frame.lineno}"
        for frame in traceback.extract_tb(exc.__traceback__)
        if (path := Path(frame.filename)).is_relative_to(APP_DIR)
    ]


async def unexpected_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    logger.error(
        "unhandled_error",
        event="error.unhandled",
        exception_type=type(exc).__name__,
        location=_app_location(exc),
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "message": "An unexpected error occurred.",
        },
    )


def register_exception_handler(app: FastAPI) -> None:

    # 1. Validation Errors (Errores de entrada Pydantic / Query / Path)
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        errors = []

        for err in exc.errors():
            loc = " -> ".join([str(x) for x in err.get("loc", [])])
            msg = err.get("msg", "Invalid data")
            errors.append({"field": loc, "message": msg})

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"error": "Validation Error", "details": errors},
        )

    # Database errors
    @app.exception_handler(SQLAlchemyError)
    async def database_exception_handler(request: Request, exc: Exception):
        logger.error(
            "database_error",
            event="error.database",
            exception_type=type(exc).__name__,
            sqlstate=getattr(getattr(exc, "orig", None), "sqlstate", None),
            location=_app_location(exc),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Error in database",
                "message": "There was a problem processing the request in storage.",
            },
        )

    # Errors raised by the outer middleware, beyond UnexpectedErrorMiddleware
    app.add_exception_handler(Exception, unexpected_exception_handler)
