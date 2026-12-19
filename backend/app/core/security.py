from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets

import jwt

from app.core.config import settings

ALGORITHM = "pbkdf2_sha256"
JWT_LEEWAY_SECONDS = 5
ITERATIONS = 600_000
SALT_BYTES = 16

JWT_ALGORITHM = "HS256"

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(SALT_BYTES)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"{ALGORITHM}${ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(plain: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, hash_hex = stored.split("$")
        salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(hash_hex)
        iterations = int(iterations)
    except ValueError:
        return False
    if algorithm != ALGORITHM or iterations <= 0:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", plain.encode(), salt, iterations)
    return hmac.compare_digest(dk, expected)

def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.JWT_SECRET,
        algorithms=[JWT_ALGORITHM],
        leeway=JWT_LEEWAY_SECONDS,
    )