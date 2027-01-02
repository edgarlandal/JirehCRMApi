from app.modules.auth.domain.entities.refresh_token import RefreshToken
from app.modules.auth.infrastructure.persistence.models.refresh_token_model import (
    RefreshToken as RefreshTokenModel,
)


def to_domain(model: RefreshTokenModel) -> RefreshToken:
    return RefreshToken(
        id=model.id,
        user_email=model.user_email,
        token_hash=model.token_hash,
        family_id=model.family_id,
        expires_at=model.expires_at,
        revoked=model.revoked,
        used_at=model.used_at,
    )


def to_new_model(token: RefreshToken) -> RefreshTokenModel:
    """El identificador y la fecha de creación los asigna el modelo."""
    return RefreshTokenModel(
        user_email=token.user_email,
        token_hash=token.token_hash,
        family_id=token.family_id,
        expires_at=token.expires_at,
        revoked=token.revoked,
        used_at=token.used_at,
    )
