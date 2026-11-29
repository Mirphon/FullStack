from datetime import datetime, timedelta, timezone
from hashlib import sha256

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import HTTPException

from app.config import settings

password_hasher = PasswordHasher()
dummy_hash = password_hasher.hash("unused-login-password")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def token_hash(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def unauthorized():
    return HTTPException(401, "Сессия недействительна. Войдите снова.", headers={"WWW-Authenticate": "Bearer"})


def is_active(session) -> bool:
    if session is None or session.revoked:
        return False
    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at > datetime.now(timezone.utc)


def create_access_token(session) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(session.user_id), "sid": session.id, "type": "access", "iat": now,
         "exp": now + timedelta(minutes=settings.access_token_minutes)},
        settings.jwt_secret.get_secret_value(), algorithm="HS256",
    )
