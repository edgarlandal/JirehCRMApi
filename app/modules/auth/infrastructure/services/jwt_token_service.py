import hashlib
import hmac
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.core.config import settings
from app.modules.auth.application.dto.session import IssuedSession, SessionTokens
from app.modules.auth.application.ports.token_service import TokenService, TokenType
from app.modules.auth.domain.exceptions import InvalidToken


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def password_fingerprint(hashed_password: str) -> str:
    """Identifica la contraseña vigente sin exponer su hash en el token."""
    return hmac.new(
        settings.JWT_SECRET_KEY.encode(),
        f"password-fingerprint:{hashed_password}".encode(),
        hashlib.sha256,
    ).hexdigest()


def create_jwt_token(data: dict, expire_data: timedelta, token_type: TokenType) -> str:
    to_encode = data.copy()
    now = datetime.now(UTC)
    to_encode.update(
        {
            "exp": now + expire_data,
            "iat": now,
            "jti": str(uuid.uuid4()),
            "type": token_type,
        }
    )
    return jwt.encode(
        to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def create_access_token(data: dict) -> str:
    return create_jwt_token(
        data,
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "access",
    )


def create_refresh_token(data: dict) -> str:
    return create_jwt_token(
        data,
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        "refresh",
    )


def decode_acces_token(token: str, expected_type: TokenType) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub", "type"], "verify_exp": True},
        )
    except jwt.ExpiredSignatureError as exc:
        raise InvalidToken("El token expiró.") from exc
    except jwt.PyJWTError as exc:
        raise InvalidToken("El token es inválido.") from exc

    if payload["type"] != expected_type:
        raise InvalidToken(f"Tipo de token inválido: se esperaba {expected_type}.")
    return payload


class JWTTokenService(TokenService):
    def issue(self, email: str, family_id: str, hashed_password: str) -> IssuedSession:
        refresh_token = create_refresh_token({"sub": email, "family_id": family_id})
        return IssuedSession(
            tokens=SessionTokens(
                access_token=create_access_token(
                    {"sub": email, "pwd": password_fingerprint(hashed_password)}
                ),
                refresh_token=refresh_token,
            ),
            refresh_token_hash=hash_token(refresh_token),
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )

    def read_subject(self, token: str, expected_type: TokenType) -> str:
        return decode_acces_token(token, expected_type)["sub"]

    def matches_password(self, token: str, hashed_password: str) -> bool:
        fingerprint = decode_acces_token(token, "access").get("pwd")
        # shortcut: acepta tokens anteriores a la huella; exigirla cuando hayan
        # pasado ACCESS_TOKEN_EXPIRE_MINUTES desde el despliegue.
        if fingerprint is None:
            return True
        return hmac.compare_digest(fingerprint, password_fingerprint(hashed_password))

    def hash(self, token: str) -> str:
        return hash_token(token)
