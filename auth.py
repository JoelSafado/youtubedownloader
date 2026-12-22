"""Login, senha e token JWT."""
import datetime as dt
import math

import jwt
from passlib.context import CryptContext

import config

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ------------------------------------------------------------------ senha
def hash_password(raw: str) -> str:
    # bcrypt só aceita 72 bytes; truncamos para nunca dar erro
    return pwd.hash(raw[:72])


def verify_password(raw: str, hashed: str) -> bool:
    try:
        return pwd.verify(raw[:72], hashed)
    except Exception:
        return False


# ------------------------------------------------------------------ token
def create_token(user_id: int, username: str, is_admin: bool) -> str:
    payload = {
        "sub": str(user_id),
        "username": username,
        "admin": bool(is_admin),
        "exp": dt.datetime.utcnow() + dt.timedelta(hours=config.TOKEN_HOURS),
        "iat": dt.datetime.utcnow(),
    }
    return jwt.encode(payload, config.SECRET_KEY, algorithm=config.ALGORITHM)


def decode_token(token: str):
    """Retorna o payload ou None se inválido/expirado."""
    try:
        return jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
    except Exception:
        return None


# ------------------------------------------------------------------ helpers
def days_left(expires_at) -> int:
    """Quantos dias inteiros faltam. Negativo = expirado.

    Usa ceil para que "6,99 dias" conte como 7 (o usuário vê o tempo cheio).
    """
    if not expires_at:
        return 0
    delta = expires_at - dt.datetime.utcnow()
    if delta.total_seconds() <= 0:
        return 0
    return int(math.ceil(delta.total_seconds() / 86400))


def is_active(expires_at) -> bool:
    return bool(expires_at) and expires_at > dt.datetime.utcnow()
