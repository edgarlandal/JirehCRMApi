from datetime import datetime, timezone
from typing import Annotated

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    model_validator,
)

from app.schemas.pagination import PaginationParams


def as_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc)


UTCDateTime = Annotated[AwareDatetime, AfterValidator(as_utc)]


class CRMFilters(PaginationParams, BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    created_from: UTCDateTime | None = None
    created_until: UTCDateTime | None = None

    @model_validator(mode="after")
    def validate_date_ranges(self):
        for start, end in (
            ("created_from", "created_until"),
            ("occurred_from", "occurred_until"),
            ("starts_from", "starts_until"),
        ):
            low, high = getattr(self, start, None), getattr(self, end, None)
            if low is not None and high is not None and low > high:
                raise ValueError(f"{start} must not be after {end}")
        return self
