from datetime import UTC, datetime


def normalize_utc(value: datetime) -> datetime:
    """Normalize persisted dates; SQLite returns UTC timestamps without a timezone."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
