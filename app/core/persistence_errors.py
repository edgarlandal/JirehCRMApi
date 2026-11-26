"""Translate known storage constraints without hiding unexpected database errors."""

from typing import NoReturn

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

CONSTRAINT_MESSAGES = {
    "23505": "A record with these unique values already exists",
    "23503": "A referenced record changed or is still in use",
    "23514": "The operation violates a data constraint",
    "23502": "A required value is missing",
    "SQLITE_CONSTRAINT_UNIQUE": "A record with these unique values already exists",
    "SQLITE_CONSTRAINT_FOREIGNKEY": "A referenced record changed or is still in use",
    "SQLITE_CONSTRAINT_CHECK": "The operation violates a data constraint",
    "SQLITE_CONSTRAINT_TRIGGER": "The operation violates a data constraint",
    "SQLITE_CONSTRAINT_NOTNULL": "A required value is missing",
}


def integrity_conflict(exc: IntegrityError) -> NoReturn:
    original = exc.orig
    postgres_code = getattr(original, "sqlstate", None) or getattr(
        original, "pgcode", None
    )
    sqlite_code = getattr(original, "sqlite_errorname", None)
    message = CONSTRAINT_MESSAGES.get(postgres_code) or CONSTRAINT_MESSAGES.get(
        sqlite_code
    )
    if message is None:
        raise exc
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message) from exc
