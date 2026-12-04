import hashlib
import secrets
import pytest

from app.core.security import hash_password, verify_password


def test_same_password_produces_different_hashes():
    assert hash_password("secret-123") != hash_password("secret-123")


def test_verify_password_accepts_correct_and_rejects_wrong():
    stored = hash_password("mon-mot-de-passe")

    assert verify_password("mon-mot-de-passe", stored) is True
    assert verify_password("mauvais-mot-de-passe", stored) is False


@pytest.mark.parametrize(
    "malformed_hash",
    [
        "x",
        "",
        "pbkdf2_sha256$600000$trop_court",
        "md5$600000$aabb$ccdd",
        "pbkdf2_sha256$pas_un_entier$aabb$ccdd",
        "pbkdf2_sha256$0$aabb$ccdd",
        "pbkdf2_sha256$1000$zzzz$ccdd",
    ],
)
def test_verify_password_rejects_malformed_hash_without_error(malformed_hash):
    assert verify_password("secret-123", malformed_hash) is False


def test_verify_password_works_with_different_iteration_count():
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", b"secret-123", salt, 10_000)
    old_hash = f"pbkdf2_sha256$10000${salt.hex()}${dk.hex()}"

    assert verify_password("secret-123", old_hash) is True
    assert verify_password("autre", old_hash) is False