from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.users.application.use_cases.create_user import CreateUserUseCase
from app.modules.users.domain.repositories.user_repository import UserRepository
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_user_repository import (
    SQLAlchemyUserRepository,
)
from app.modules.users.infrastructure.services.argon2_password_hasher import (
    Argon2PasswordHasher,
)


def get_user_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> UserRepository:
    return SQLAlchemyUserRepository(db)


def get_create_user_use_case(
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> CreateUserUseCase:
    return CreateUserUseCase(users, Argon2PasswordHasher())
