from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger

from app.modules.auth.presentation.http.dependencies import require_role
from app.modules.users.application.dto.user_dto import CreateUser, UpdateUser
from app.modules.users.application.use_cases.create_user import CreateUserUseCase
from app.modules.users.application.use_cases.delete_user import DeleteUserUseCase
from app.modules.users.application.use_cases.get_user import GetUserUseCase
from app.modules.users.application.use_cases.list_users import ListUsersUseCase
from app.modules.users.application.use_cases.update_user import UpdateUserUseCase
from app.modules.users.domain.exceptions import (
    DuplicateUserEmail,
    LastActiveAdmin,
    UserHasHistory,
    UserNotFound,
)
from app.modules.users.domain.repositories.user_repository import UserRepository
from app.modules.users.infrastructure.persistence.models.user_model import (
    User,
    UserRole,
)
from app.modules.users.infrastructure.services.argon2_password_hasher import (
    Argon2PasswordHasher,
)
from app.modules.users.presentation.http.dependencies import get_user_repository
from app.modules.users.presentation.http.schemas.user import (
    UserAdminUpdate,
    UserCreate,
    UserReponse,
)
from app.schemas.pagination import PaginateResponse, PaginationParams

admin_required = require_role([UserRole.ADMIN])

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(admin_required)],
)


@router.post("", response_model=UserReponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    actor: Annotated[User, Depends(admin_required)],
    user_in: UserCreate,
    users: Annotated[UserRepository, Depends(get_user_repository)],
):
    try:
        user = await CreateUserUseCase(users, Argon2PasswordHasher()).execute(
            CreateUser(
                str(user_in.email),
                user_in.password,
                user_in.firstname,
                user_in.lastname,
            )
        )
    except DuplicateUserEmail as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    logger.info(
        "user_created",
        event="admin.user_created",
        actor_id=str(actor.id),
        user_id=str(user.id),
    )
    return user


@router.get("", response_model=PaginateResponse[UserReponse])
async def list_users(
    actor: Annotated[User, Depends(admin_required)],
    users: Annotated[UserRepository, Depends(get_user_repository)],
    pagination: Annotated[PaginationParams, Depends()],
):
    records, total = await ListUsersUseCase(users).execute(
        pagination.offset, pagination.limit
    )
    result = PaginateResponse[UserReponse](
        items=[UserReponse.model_validate(record) for record in records],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    logger.info("users_listed", event="admin.users_listed", actor_id=str(actor.id))
    return result


@router.get("/{user_id}", response_model=UserReponse)
async def get_user_by_id(
    user_id: UUID, users: Annotated[UserRepository, Depends(get_user_repository)]
):
    try:
        return await GetUserUseCase(users).execute(user_id)
    except UserNotFound as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc


@router.patch("/{user_id}", response_model=UserReponse)
async def update_user(
    user_id: UUID,
    user_in: UserAdminUpdate,
    actor: Annotated[User, Depends(admin_required)],
    users: Annotated[UserRepository, Depends(get_user_repository)],
):
    try:
        user = await UpdateUserUseCase(users).execute(
            user_id,
            UpdateUser(**user_in.model_dump(exclude_unset=True)),
        )
    except UserNotFound as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    except LastActiveAdmin as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    logger.info(
        "user_updated",
        event="admin.user_updated",
        actor_id=str(actor.id),
        user_id=str(user.id),
        fields=list(user_in.model_fields_set),
    )
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    actor: Annotated[User, Depends(admin_required)],
    users: Annotated[UserRepository, Depends(get_user_repository)],
):
    actor_id = str(actor.id)
    try:
        await DeleteUserUseCase(users).execute(user_id)
    except UserNotFound as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    except (LastActiveAdmin, UserHasHistory) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    logger.info(
        "user_deleted",
        event="admin.user_deleted",
        actor_id=actor_id,
        user_id=str(user_id),
    )
