from app.modules.users.domain.entities.user import User, UserRole
from app.modules.users.infrastructure.persistence.models.user_model import (
    UserModel,
)
from app.modules.users.infrastructure.persistence.models.user_model import (
    UserRole as UserModelRole,
)


def to_domain(model: UserModel) -> User:
    return User(
        id=model.id,
        email=model.email,
        hashed_password=model.hashed_password,
        firstname=model.firstname,
        lastname=model.lastname,
        role=UserRole(model.role.value),
        is_active=model.is_active,
        is_verified=model.is_verified,
        created_at=model.created_at,
        updated_at=model.updated_at,
        last_login_at=model.last_login_at,
    )


def to_model(user: User) -> UserModel:
    values = {
        "email": user.email,
        "hashed_password": user.hashed_password,
        "firstname": user.firstname,
        "lastname": user.lastname,
        "role": UserModelRole(user.role.value),
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "last_login_at": user.last_login_at,
    }
    if user.id is not None:
        values["id"] = user.id
    if user.created_at is not None:
        values["created_at"] = user.created_at
    if user.updated_at is not None:
        values["updated_at"] = user.updated_at
    return UserModel(**values)
