from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.users.application.use_cases.create_user import CreateUserUseCase
from app.modules.users.application.use_cases.legacy_user_service import (
    UserService as LegacyUserService,
)
from app.modules.users.domain.repositories.user_repository import UserRepository
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_legacy_user_repository import (
    UserRepository as LegacyUserRepository,
)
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


def get_legacy_user_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> LegacyUserRepository:
    return LegacyUserRepository(db=db)


def get_legacy_user_service(
    repo: Annotated[LegacyUserRepository, Depends(get_legacy_user_repository)],
) -> LegacyUserService:
    return LegacyUserService(repo)


def get_create_user_use_case(
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> CreateUserUseCase:
    return CreateUserUseCase(users, Argon2PasswordHasher())
