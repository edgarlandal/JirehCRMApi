from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.infrastructure.persistence.models.refresh_token_model import (
    RefreshToken,
)


class RefreshTokenRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self, user_email: str, token_hash: str, family_id: str, expires_at: datetime
    ) -> RefreshToken:
        db_token = RefreshToken(
            user_email=user_email,
            token_hash=token_hash,
            family_id=family_id,
            expires_at=expires_at,
        )
        self.db.add(db_token)
        await self.db.commit()
        await self.db.refresh(db_token)

        return db_token

    async def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        query = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def rotate(
        self, current: RefreshToken, new_token_hash: str, expires_at: datetime
    ) -> bool:
        """Canjea el token por otro en una transacción; False si ya no es canjeable."""
        result = await self.db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.id == current.id,
                RefreshToken.used_at.is_(None),
                RefreshToken.revoked.is_(False),
            )
            .values(used_at=datetime.now(UTC), revoked=True)
        )
        if result.rowcount != 1:
            return False

        self.db.add(
            RefreshToken(
                user_email=current.user_email,
                token_hash=new_token_hash,
                family_id=current.family_id,
                expires_at=expires_at,
            )
        )
        await self.db.commit()
        return True

    async def revoke(self, token_hash: str) -> bool:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.token_hash == token_hash)
            .values(revoked=True)
        )

        await self.db.execute(stmt)
        await self.db.commit()
        return True

    async def revoke_family(self, family_id: str):
        # Espera a una rotación en curso para que el UPDATE incluya su token nuevo.
        await self.db.execute(
            select(RefreshToken.id)
            .where(RefreshToken.family_id == family_id)
            .order_by(RefreshToken.id)
            .with_for_update()
        )
        await self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id)
            .values(revoked=True)
        )

        await self.db.commit()
