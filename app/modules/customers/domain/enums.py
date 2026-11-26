from enum import Enum


class CustomerType(str, Enum):
    PERSON = "PERSON"
    COMPANY = "COMPANY"


class CustomerStatus(str, Enum):
    PROSPECT = "PROSPECT"
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
