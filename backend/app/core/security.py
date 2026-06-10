"""Безопасность: хеширование паролей (PBKDF2) и JWT-токены.

Пароли хешируются стандартной библиотекой (``hashlib.pbkdf2_hmac``) — без
нативных зависимостей. Токены — HS256 через PyJWT.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings

_PBKDF2_ROUNDS = 240_000
_SALT_BYTES = 16


def hash_password(password: str) -> str:
    """Возвращает строку ``pbkdf2_sha256$rounds$salt$hash`` (hex)."""
    salt = os.urandom(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${_PBKDF2_ROUNDS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Проверяет пароль против сохранённого хеша (constant-time)."""
    try:
        algorithm, rounds_str, salt_hex, hash_hex = stored.split("$")
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    salt = bytes.fromhex(salt_hex)
    expected = bytes.fromhex(hash_hex)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(rounds_str))
    return hmac.compare_digest(digest, expected)


def create_access_token(subject: str | int, expires_minutes: int | None = None) -> str:
    """Создаёт JWT с полем ``sub`` и сроком действия."""
    settings = get_settings()
    minutes = (
        expires_minutes if expires_minutes is not None else settings.access_token_expire_minutes
    )
    now = datetime.now(UTC)
    payload = {
        "sub": str(subject),
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Декодирует и валидирует JWT. Бросает ``jwt.PyJWTError`` при ошибке."""
    settings = get_settings()
    return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
