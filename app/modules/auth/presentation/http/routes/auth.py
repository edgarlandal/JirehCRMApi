from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.rate_limit import limiter
from app.modules.auth.application.use_cases.login import LoginUseCase
from app.modules.auth.application.use_cases.logout import LogoutUseCase
from app.modules.auth.application.use_cases.refresh_session import RefreshSessionUseCase
from app.modules.auth.presentation.http.dependencies import (
    get_login_use_case,
    get_logout_use_case,
    get_refresh_session_use_case,
)
from app.modules.auth.presentation.http.schemas.auth import (
    LogoutRequest,
    RefreshTokenRequest,
    TokenRespose,
)
from app.modules.users.application.dto.user_dto import CreateUser
from app.modules.users.application.use_cases.create_user import CreateUserUseCase
from app.modules.users.domain.exceptions import DuplicateUserEmail
from app.modules.users.presentation.http.dependencies import (
    get_create_user_use_case,
)
from app.modules.users.presentation.http.schemas.user import UserCreate, UserReponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=TokenRespose)
@limiter.limit("5/minute")
async def login(
    request: Request,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    use_case: Annotated[LoginUseCase, Depends(get_login_use_case)],
):
    return await use_case.execute(form_data.username, form_data.password)


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    request: Request,
    data: LogoutRequest,
    use_case: Annotated[LogoutUseCase, Depends(get_logout_use_case)],
):
    await use_case.execute(data.refresh_token)
    return {"detail": "Successfully logged out"}


@router.post("/refresh", response_model=TokenRespose)
@limiter.limit("10/minute")
async def refresh_token(
    request: Request,
    body: RefreshTokenRequest,
    use_case: Annotated[RefreshSessionUseCase, Depends(get_refresh_session_use_case)],
):
    return await use_case.execute(body.refresh_token)


@router.post(
    "/register", response_model=UserReponse, status_code=status.HTTP_201_CREATED
)
@limiter.limit("3/hour")
async def register_user(
    request: Request,
    user_data: UserCreate,
    use_case: Annotated[CreateUserUseCase, Depends(get_create_user_use_case)],
):
    try:
        return await use_case.execute(
            CreateUser(
                email=str(user_data.email),
                password=user_data.password,
                firstname=user_data.firstname,
                lastname=user_data.lastname,
            )
        )
    except DuplicateUserEmail as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
