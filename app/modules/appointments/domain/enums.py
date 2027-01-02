from enum import Enum


class AppointmentStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    CONFIRMED = "CONFIRMED"
    COMPLETED = "COMPLETED"
    CANCELED = "CANCELED"


class AppointmentOrderField(str, Enum):
    """Campos por los que se puede ordenar el listado."""

    STARTS_AT = "starts_at"


class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"
