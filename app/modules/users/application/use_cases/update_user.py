from uuid import UUID

from app.modules.users.application.dto.user_dto import UpdateUser
from app.modules.users.application.use_cases.get_user import GetUserUseCase
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.repositories.user_repository import UserRepository


class UpdateUserUseCase:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    async def execute(self, user_id: UUID, data: UpdateUser) -> User:
        user = await GetUserUseCase(self.users).execute(user_id)
        values = {key: value for key, value in vars(data).items() if value is not None}
        return await self.users.update(user, values)
