from uuid import UUID

from app.modules.users.application.use_cases.get_user import GetUserUseCase
from app.modules.users.domain.policies.last_admin import ensure_active_admin_remains
from app.modules.users.domain.repositories.user_repository import UserRepository


class DeleteUserUseCase:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    async def execute(self, user_id: UUID) -> None:
        user = await GetUserUseCase(self.users).execute(user_id)
        ensure_active_admin_remains(await self.users.lock_active_admin_ids(), user_id)
        await self.users.delete(user)
