from typing import Protocol


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password: str, hashed_password: str | None) -> bool:
        """Con `None` (no hay cuenta) tarda lo mismo y devuelve False."""
        ...
