from app.core.security import hash_password
from app.modules.users.application.ports.password_hasher import PasswordHasher


class Argon2PasswordHasher(PasswordHasher):
    def hash(self, password: str) -> str:
        return hash_password(password)
