from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.api.dependencies.repositories import (
    get_user_repository,
)
from app.core.security import decode_acces_token
from app.models.user import User, UserRole
from app.modules.users.infrastructure.persistence.repositories.sqlalchemy_legacy_user_repository import UserRepository

oauth_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth_scheme)],
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
) -> User:
    payload = decode_acces_token(token, expected_type="access")

    email: str = payload.get("sub")
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token not contain user id"
        )

    user = await user_repo.get_by_email(email)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User not fouund"
        )

    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if getattr(current_user, "disabled", False) or not getattr(
        current_user, "is_active", True
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User inactive o disabled"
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


def require_role(allowed_roles: list[UserRole]):
    return RoleChecker(allowed_roles)


ActiveUser = Annotated[User, Depends(get_current_active_user)]
