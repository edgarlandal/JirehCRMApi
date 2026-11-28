from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.auth.application.use_cases.authenticate import AuthService
from app.modules.auth.infrastructure.persistence.repositories.sqlalchemy_refresh_token_repository import (
    RefreshTokenRepository,
)
from app.modules.auth.infrastructure.security.tokens import decode_acces_token
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.entities.user import UserRole
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_user_repository import (
    SQLAlchemyUserRepository,
)
from app.modules.users.infrastructure.services.argon2_password_hasher import (
    Argon2PasswordHasher,
)

oauth_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_refresh_token_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> RefreshTokenRepository:
    return RefreshTokenRepository(db)


def get_auth_service(
    db: Annotated[AsyncSession, Depends(get_async_db)],
    refresh_repo: Annotated[
        RefreshTokenRepository, Depends(get_refresh_token_repository)
    ],
) -> AuthService:
    return AuthService(
        user_repo=SQLAlchemyUserRepository(db),
        refresh_repo=refresh_repo,
        password_hasher=Argon2PasswordHasher(),
    )


async def get_current_user(
    token: Annotated[str, Depends(oauth_scheme)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> User:
    payload = decode_acces_token(token, expected_type="access")
    email = payload.get("sub")
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token not contain user id",
        )

    user = await SQLAlchemyUserRepository(db).get_by_email(email)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not fouund",
        )
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if getattr(current_user, "disabled", False) or not getattr(
        current_user, "is_active", True
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User inactive o disabled",
        )
    return current_user


class RoleChecker:
    def __init__(self, allowed_roles: list[UserRole]):
        self.allowed_roles = allowed_roles

    def __call__(
        self, current_user: Annotated[User, Depends(get_current_active_user)]
    ) -> User:
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted: insfficient privileges",
            )
        return current_user


def require_role(allowed_roles: list[UserRole]) -> RoleChecker:
    return RoleChecker(allowed_roles)


ActiveUser = Annotated[User, Depends(get_current_active_user)]
