from app.modules.users.application.dto.user_dto import AssignableUser
from app.modules.users.domain.repositories.user_repository import UserRepository


class ListAssignableUsersUseCase:
    """Empleados activos que pueden ser responsables, sin correo ni rol."""

    def __init__(self, users: UserRepository) -> None:
        self.users = users

    async def execute(self, skip: int, limit: int) -> tuple[list[AssignableUser], int]:
        users, total = await self.users.get_active(skip, limit)
        return [
            AssignableUser(id=user.id, name=user.full_name) for user in users
        ], total
