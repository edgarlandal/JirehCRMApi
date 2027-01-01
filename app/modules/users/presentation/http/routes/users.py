from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.modules.auth.presentation.http.dependencies import ActiveUser, require_role
from app.modules.users.application.dto.user_dto import CreateUser, UpdateUser
from app.modules.users.application.use_cases.create_user import CreateUserUseCase
from app.modules.users.application.use_cases.delete_user import DeleteUserUseCase
from app.modules.users.application.use_cases.get_user import GetUserUseCase
from app.modules.users.application.use_cases.update_user import UpdateUserUseCase
from app.modules.users.domain.exceptions import (
    DuplicateUserEmail,
    LastActiveAdmin,
    UserHasHistory,
    UserNotFound,
)
from app.modules.users.domain.repositories.user_repository import UserRepository
from app.modules.users.infrastructure.persistence.models.user_model import (
    User as UserModel,
)
from app.modules.users.infrastructure.persistence.models.user_model import (
    UserRole as UserModelRole,
)
from app.modules.users.presentation.http.dependencies import (
    get_create_user_use_case,
    get_user_repository,
)
from app.modules.users.presentation.http.schemas.user import (
    UserCreate,
    UserProfileUpdate,
    UserReponse,
)

router = APIRouter(
    prefix="/users",
    tags=["Users"],
    dependencies=[Depends(require_role([UserModelRole.USER, UserModelRole.ADMIN]))],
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


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def delete_profile(
    actor: Annotated[UserModel, Depends(require_role([UserModelRole.USER]))],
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
