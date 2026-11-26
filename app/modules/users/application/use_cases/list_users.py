from collections.abc import Sequence

from app.modules.users.domain.entities.user import User
from app.modules.users.domain.repositories.user_repository import UserRepository


class ListUsersUseCase:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    async def execute(self, skip: int, limit: int) -> tuple[Sequence[User], int]:
        return await self.users.get_all(skip, limit)
