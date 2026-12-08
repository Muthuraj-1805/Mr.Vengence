from functools import lru_cache
from hashlib import sha256
from secrets import token_urlsafe
from threading import BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from app.config import get_settings

hash_slots = BoundedSemaphore(2)


@lru_cache
def password_hasher():
    settings = get_settings()
    return PasswordHasher(
        memory_cost=settings.alter_argon_memory,
        time_cost=settings.alter_argon_time,
        parallelism=settings.alter_argon_parallelism,
    )


@lru_cache
def dummy_hash():
    return hash_password(token_urlsafe(32))


def hash_password(password: str) -> str:
    with hash_slots:
        return password_hasher().hash(password)


def matches(encoded: str, password: str) -> bool:
    try:
        with hash_slots:
            return password_hasher().verify(encoded, password)
    except VerificationError:
        return False


def digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def csrf_token(token: str) -> str:
    return digest("alter:csrf:" + token)

