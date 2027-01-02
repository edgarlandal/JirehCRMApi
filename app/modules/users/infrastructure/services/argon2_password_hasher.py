import secrets

from argon2 import PasswordHasher as Argon2
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.modules.users.application.ports.password_hasher import PasswordHasher

# Hash de un valor que nadie conoce, para las cuentas que no existen.
_DECOY_HASH = Argon2().hash(secrets.token_urlsafe())


class Argon2PasswordHasher(PasswordHasher):
    def __init__(self) -> None:
        self._hasher = Argon2()

    def hash(self, password: str) -> str:
        return self._hasher.hash(password)

    def verify(self, password: str, hashed_password: str | None) -> bool:
        try:
            return self._hasher.verify(hashed_password or _DECOY_HASH, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False


_default_hasher = Argon2PasswordHasher()


def hash_password(password: str) -> str:
    return _default_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return _default_hasher.verify(password, hashed_password)
