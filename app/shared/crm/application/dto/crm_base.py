from datetime import datetime
from typing import Annotated, Any, ClassVar
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.shared.crm.application.queries import CRMFilters, UTCDateTime

__all__ = [
    "CRMFilters",
    "CRMInput",
    "CRMPatch",
    "CRMResponse",
    "Content",
    "Name",
    "UTCDateTime",
]

Name = Annotated[str, Field(min_length=1, max_length=255)]
Content = Annotated[str, Field(min_length=1, max_length=20000)]


class CRMInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class CRMPatch(CRMInput):
    nonnullable: ClassVar[set[str]] = set()
    expected_updated_at: UTCDateTime | None = None

    @model_validator(mode="after")
    def reject_explicit_null(self):
        for field in self.model_fields_set & (
            self.nonnullable | {"expected_updated_at"}
        ):
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self

    def changes(self) -> dict[str, Any]:
        """Solo los campos editables enviados."""
        return self.model_dump(exclude_unset=True, exclude={"expected_updated_at"})

    def expected(self) -> dict[str, object]:
        """Valores que el registro debe conservar para aceptar la edición."""
        if self.expected_updated_at is None:
            return {}
        return {"updated_at": self.expected_updated_at}


class CRMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime
    updated_at: datetime
