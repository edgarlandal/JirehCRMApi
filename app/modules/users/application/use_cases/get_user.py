from uuid import UUID

from app.modules.users.domain.entities.user import User
from app.modules.users.domain.exceptions import UserNotFound
from app.modules.users.domain.repositories.user_repository import UserRepository


class GetUserUseCase:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    async def execute(self, user_id: UUID) -> User:
        user = await self.users.get_by_id(user_id)
        if user is None:
            raise UserNotFound("User not found")
        return user
