from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.domain.entities.refresh_token import RefreshToken
from app.modules.auth.domain.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)
from app.modules.auth.infrastructure.persistence.mappers.refresh_token_mapper import (
    to_domain,
    to_new_model,
)
from app.modules.auth.infrastructure.persistence.models.refresh_token_model import (
    RefreshToken as RefreshTokenModel,
)


class SQLAlchemyRefreshTokenRepository(RefreshTokenRepository):
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def add(self, token: RefreshToken) -> None:
        self.db.add(to_new_model(token))
        await self.db.flush()

    async def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        query = select(RefreshTokenModel).where(
            RefreshTokenModel.token_hash == token_hash
        )
        result = await self.db.execute(query)
        model = result.scalars().first()
        return to_domain(model) if model else None

    async def rotate(self, current: RefreshToken, new: RefreshToken) -> bool:
        # Primero el INSERT: su clave foránea bloquea al usuario antes que al token,
        # en el mismo orden que el cambio de contraseña.
        self.db.add(to_new_model(new))
        await self.db.flush()
        result = await self.db.execute(
            update(RefreshTokenModel)
            .where(
                RefreshTokenModel.id == current.id,
                RefreshTokenModel.used_at.is_(None),
                RefreshTokenModel.revoked.is_(False),
            )
            .values(used_at=datetime.now(UTC), revoked=True)
        )
        if result.rowcount != 1:
            await self.db.rollback()
            return False

        await self.db.commit()
        return True

    async def revoke(self, token_hash: str) -> None:
        stmt = (
            update(RefreshTokenModel)
            .where(RefreshTokenModel.token_hash == token_hash)
            .values(revoked=True)
        )

        await self.db.execute(stmt)
        await self.db.commit()

    async def revoke_all(self, user_email: str) -> None:
        await self.db.execute(
            update(RefreshTokenModel)
            .where(
                RefreshTokenModel.user_email == user_email,
                RefreshTokenModel.revoked.is_(False),
            )
            .values(revoked=True)
        )

    async def revoke_family(self, family_id: str) -> None:
        # Espera a una rotación en curso para que el UPDATE incluya su token nuevo.
        await self.db.execute(
            select(RefreshTokenModel.id)
            .where(RefreshTokenModel.family_id == family_id)
            .order_by(RefreshTokenModel.id)
            .with_for_update()
        )
        await self.db.execute(
            update(RefreshTokenModel)
            .where(RefreshTokenModel.family_id == family_id)
            .values(revoked=True)
        )

        await self.db.commit()
