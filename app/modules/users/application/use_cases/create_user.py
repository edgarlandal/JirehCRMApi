from app.modules.users.application.dto.user_dto import CreateUser
from app.modules.users.application.ports.password_hasher import PasswordHasher
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.modules.users.domain.exceptions import DuplicateUserEmail
from app.modules.users.domain.policies.email import normalize_email
from app.modules.users.domain.repositories.user_repository import UserRepository


class CreateUserUseCase:
    def __init__(self, users: UserRepository, passwords: PasswordHasher) -> None:
        self.users = users
        self.passwords = passwords

    async def execute(self, data: CreateUser) -> User:
        email = normalize_email(data.email)
        if await self.users.get_by_email(email):
            raise DuplicateUserEmail("Email is registerd")
        return await self.users.create(
            User(
                id=None,  # Assigned by the persistence adapter.
                email=email,
                hashed_password=self.passwords.hash(data.password),
                firstname=data.firstname.strip(),
                lastname=data.lastname.strip(),
                role=UserRole.USER,
                is_active=True,
                is_verified=False,
                created_at=None,
                updated_at=None,
            )
        )
