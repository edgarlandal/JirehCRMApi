from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.core.rate_limit import limiter, user_key
from app.modules.auth.application.use_cases.change_password import (
    ChangePasswordUseCase,
)
from app.modules.auth.presentation.http.dependencies import (
    ActiveUser,
    get_change_password_use_case,
    require_role,
)
from app.modules.auth.presentation.http.schemas.auth import TokenRespose
from app.modules.users.application.dto.user_dto import CreateUser, UpdateUser
from app.modules.users.application.use_cases.create_user import CreateUserUseCase
from app.modules.users.application.use_cases.delete_user import DeleteUserUseCase
from app.modules.users.application.use_cases.get_user import GetUserUseCase
from app.modules.users.application.use_cases.list_assignable_users import (
    ListAssignableUsersUseCase,
)
from app.modules.users.application.use_cases.update_user import UpdateUserUseCase
from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.modules.users.domain.exceptions import (
    DuplicateUserEmail,
    LastActiveAdmin,
    UserHasHistory,
    UserNotFound,
)
from app.modules.users.domain.repositories.user_repository import UserRepository
from app.modules.users.presentation.http.dependencies import (
    get_create_user_use_case,
    get_user_repository,
)
from app.modules.users.presentation.http.schemas.user import (
    AssignableUserResponse,
    ChangePasswordRequest,
    UserCreate,
    UserProfileUpdate,
    UserReponse,
)
from app.schemas.pagination import PaginateResponse, PaginationParams

router = APIRouter(
    prefix="/users",
    tags=["Users"],
    dependencies=[Depends(require_role([UserRole.USER, UserRole.ADMIN]))],
)


@router.post("", response_model=UserReponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_in: UserCreate,
    use_case: Annotated[CreateUserUseCase, Depends(get_create_user_use_case)],
):
    try:
        return await use_case.execute(
            CreateUser(
                email=str(user_in.email),
                password=user_in.password,
                firstname=user_in.firstname,
                lastname=user_in.lastname,
            )
        )
    except DuplicateUserEmail as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/assignable", response_model=PaginateResponse[AssignableUserResponse])
async def list_assignable_users(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    pagination: Annotated[PaginationParams, Depends()],
):
    records, total = await ListAssignableUsersUseCase(users).execute(
        pagination.offset, pagination.limit
    )
    return PaginateResponse[AssignableUserResponse](
        items=[AssignableUserResponse.model_validate(record) for record in records],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get("/me", response_model=UserReponse)
async def get_my_profile(
    curr_user: ActiveUser,
    users: Annotated[UserRepository, Depends(get_user_repository)],
):
    try:
        return await GetUserUseCase(users).execute(curr_user.id)
    except UserNotFound as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc


@router.patch("/me", response_model=UserReponse)
async def update_profile(
    user_in: UserProfileUpdate,
    actor: ActiveUser,
    users: Annotated[UserRepository, Depends(get_user_repository)],
):
    try:
        return await UpdateUserUseCase(users).execute(
            actor.id,
            UpdateUser(**user_in.model_dump(exclude_unset=True)),
        )
    except UserNotFound as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc


@router.post("/me/password", response_model=TokenRespose)
@limiter.limit("5/minute", key_func=user_key)
async def change_password(
    request: Request,
    data: ChangePasswordRequest,
    actor: ActiveUser,
    use_case: Annotated[ChangePasswordUseCase, Depends(get_change_password_use_case)],
):
    return await use_case.execute(actor, data.current_password, data.new_password)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def delete_profile(
    actor: Annotated[User, Depends(require_role([UserRole.USER]))],
    users: Annotated[UserRepository, Depends(get_user_repository)],
):
    try:
        await DeleteUserUseCase(users).execute(actor.id)
    except UserNotFound as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    except (LastActiveAdmin, UserHasHistory) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


__all__ = ["router"]
