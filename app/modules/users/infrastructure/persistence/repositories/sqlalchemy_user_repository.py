from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.domain.entities.user import User
from app.modules.users.domain.enums import UserRole
from app.modules.users.domain.exceptions import UserHasHistory
from app.modules.users.domain.repositories.user_repository import UserRepository
from app.modules.users.infrastructure.persistence.mappers.user_mapper import (
    to_domain,
    to_model,
)
from app.modules.users.infrastructure.persistence.models.user_model import (
    UserModel,
)


class SQLAlchemyUserRepository(UserRepository):
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, user: User) -> User:
        return await self._save(to_model(user))

    async def update(self, user: User, values: dict[str, Any]) -> User:
        model = await self._get_model_by_id(user.id)
        if model is None:
            return user
        for key, value in values.items():
            setattr(model, key, value)
        return await self._save(model)

    async def record_login(
        self, user_id: UUID, verified_hash: str, at: datetime
    ) -> bool:
        result = await self.db.execute(
            update(UserModel)
            .where(
                UserModel.id == user_id,
                UserModel.hashed_password == verified_hash,
            )
            .values(last_login_at=at)
        )
        return result.rowcount == 1

    async def replace_password(
        self, user_id: UUID, current_hash: str, new_hash: str
    ) -> bool:
        # FOR UPDATE frena también las claves foráneas de las sesiones nuevas; el
        # bloqueo del UPDATE no lo haría.
        locked = await self.db.scalar(
            select(UserModel.id)
            .where(UserModel.id == user_id, UserModel.hashed_password == current_hash)
            .with_for_update()
        )
        if locked is None:
            return False
        await self.db.execute(
            update(UserModel)
            .where(UserModel.id == user_id)
            .values(hashed_password=new_hash)
        )
        return True

    async def delete(self, user: User) -> None:
        model = await self._get_model_by_id(user.id)
        if model is None:
            return
        try:
            await self.db.delete(model)
            await self.db.commit()
        except IntegrityError as exc:
            # Al borrar solo puede fallar una clave foránea RESTRICT del historial.
            await self.db.rollback()
            raise UserHasHistory(
                "User has CRM history and can only be deactivated"
            ) from exc
        except SQLAlchemyError:
            await self.db.rollback()
            raise

    async def lock_active_admin_ids(self) -> set[UUID]:
        # El orden fijo evita interbloqueos entre peticiones simultáneas.
        result = await self.db.scalars(
            select(UserModel.id)
            .where(UserModel.role == UserRole.ADMIN, UserModel.is_active.is_(True))
            .order_by(UserModel.id)
            .with_for_update()
        )
        return set(result)

    async def get_by_email(self, email: str) -> User | None:
        try:
            result = await self.db.execute(
                select(UserModel).where(UserModel.email == email)
            )
            model = result.scalar_one_or_none()
            return to_domain(model) if model else None
        except SQLAlchemyError:
            await self.db.rollback()
            raise

    async def get_by_id(self, user_id: UUID) -> User | None:
        model = await self._get_model_by_id(user_id)
        return to_domain(model) if model else None

    async def get_all(self, skip: int, limit: int) -> tuple[Sequence[User], int]:
        total = await self.db.scalar(select(func.count()).select_from(UserModel))
        statement = (
            select(UserModel)
            .order_by(UserModel.created_at, UserModel.id)
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(statement)
        return [to_domain(row) for row in result.scalars().all()], total or 0

    async def get_active(self, skip: int, limit: int) -> tuple[Sequence[User], int]:
        is_active = UserModel.is_active.is_(True)
        total = await self.db.scalar(
            select(func.count()).select_from(UserModel).where(is_active)
        )
        result = await self.db.scalars(
            select(UserModel)
            .where(is_active)
            .order_by(UserModel.firstname, UserModel.lastname, UserModel.id)
            .offset(skip)
            .limit(limit)
        )
        return [to_domain(row) for row in result], total or 0

    async def _get_model_by_id(self, user_id: UUID | None) -> UserModel | None:
        if user_id is None:
            return None
        try:
            result = await self.db.execute(
                select(UserModel).where(UserModel.id == user_id)
            )
            return result.scalar_one_or_none()
        except SQLAlchemyError:
            await self.db.rollback()
            raise

    async def _save(self, model: UserModel) -> User:
        try:
            self.db.add(model)
            await self.db.commit()
            await self.db.refresh(model)
            return to_domain(model)
        except SQLAlchemyError:
            await self.db.rollback()
            raise
