from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_db
from app.modules.auth.application.ports.token_service import TokenService
from app.modules.auth.application.ports.transaction import Transaction
from app.modules.auth.application.use_cases.change_password import (
    ChangePasswordUseCase,
)
from app.modules.auth.application.use_cases.login import LoginUseCase
from app.modules.auth.application.use_cases.logout import LogoutUseCase
from app.modules.auth.application.use_cases.refresh_session import RefreshSessionUseCase
from app.modules.auth.domain.exceptions import InvalidToken
from app.modules.auth.domain.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)
from app.modules.auth.infrastructure.persistence.repositories.sqlalchemy_refresh_token_repository import (
    SQLAlchemyRefreshTokenRepository,
)
from app.modules.auth.infrastructure.services.jwt_token_service import JWTTokenService
from app.modules.auth.infrastructure.services.sqlalchemy_transaction import (
    SQLAlchemyTransaction,
)
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.modules.users.domain.repositories.user_repository import UserRepository
from app.modules.users.infrastructure.services.argon2_password_hasher import (
    Argon2PasswordHasher,
)
from app.modules.users.presentation.http.dependencies import get_user_repository

oauth_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


Users = Annotated[UserRepository, Depends(get_user_repository)]


def get_refresh_token_repository(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> RefreshTokenRepository:
    return SQLAlchemyRefreshTokenRepository(db)


def get_token_service() -> TokenService:
    return JWTTokenService()


Sessions = Annotated[RefreshTokenRepository, Depends(get_refresh_token_repository)]
Tokens = Annotated[TokenService, Depends(get_token_service)]


def get_transaction(
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> Transaction:
    return SQLAlchemyTransaction(db)


CurrentTransaction = Annotated[Transaction, Depends(get_transaction)]


def get_login_use_case(
    users: Users,
    sessions: Sessions,
    tokens: Tokens,
    transaction: CurrentTransaction,
) -> LoginUseCase:
    return LoginUseCase(users, sessions, Argon2PasswordHasher(), tokens, transaction)


def get_change_password_use_case(
    users: Users,
    sessions: Sessions,
    tokens: Tokens,
    transaction: CurrentTransaction,
) -> ChangePasswordUseCase:
    return ChangePasswordUseCase(
        users, sessions, Argon2PasswordHasher(), tokens, transaction
    )


def get_refresh_session_use_case(
    users: Users, sessions: Sessions, tokens: Tokens
) -> RefreshSessionUseCase:
    return RefreshSessionUseCase(users, sessions, tokens)


def get_logout_use_case(sessions: Sessions, tokens: Tokens) -> LogoutUseCase:
    return LogoutUseCase(sessions, tokens)


async def get_current_user(
    token: Annotated[str, Depends(oauth_scheme)], users: Users, tokens: Tokens
) -> User:
    email = tokens.read_subject(token, "access")
    user = await users.get_by_email(email)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not fouund",
        )
    if not tokens.matches_password(token, user.hashed_password):
        raise InvalidToken("El token es inválido.")
    return user


async def get_current_active_user(
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if getattr(current_user, "disabled", False) or not getattr(
        current_user, "is_active", True
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User inactive o disabled",
        )
    request.state.user_id = current_user.id  # Lo usan los límites por usuario.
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
