from dataclasses import asdict
from uuid import UUID

from app.modules.users.application.dto.user_dto import UpdateUser
from app.modules.users.application.use_cases.get_user import GetUserUseCase
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.modules.users.domain.policies.last_admin import ensure_active_admin_remains
from app.modules.users.domain.repositories.user_repository import UserRepository


class UpdateUserUseCase:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    async def execute(self, user_id: UUID, data: UpdateUser) -> User:
        user = await GetUserUseCase(self.users).execute(user_id)
        if data.is_active is False or data.role not in (None, UserRole.ADMIN):
            ensure_active_admin_remains(
                await self.users.lock_active_admin_ids(), user_id
            )
        values = {
            key: value for key, value in asdict(data).items() if value is not None
        }
        return await self.users.update(user, values)
