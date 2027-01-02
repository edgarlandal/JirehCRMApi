import re
from typing import Annotated

from pydantic import AfterValidator, Field

MAX_PASSWORD_LENGTH = 128


def validate_password_policy(value: str) -> str:
    if len(value) < 8:
        raise ValueError("The password must be at least 8 character long")
    if not re.search(r"[A-Z]", value):
        raise ValueError("It must include at least one capital letter")
    if not re.search(r"[a-z]", value):
        raise ValueError("It must include at least one lowercase letter")
    if not re.search(r"[0-9]", value):
        raise ValueError("It must include at least one number")
    return value


NewPassword = Annotated[
    str, Field(max_length=MAX_PASSWORD_LENGTH), AfterValidator(validate_password_policy)
]
