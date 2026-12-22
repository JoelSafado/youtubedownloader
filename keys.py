"""Geração e resgate de keys de ativação.

Formato do código: XXXX-XXXX-XXXX  (sem letras ambíguas: 0/O, 1/I/L)
"""
import datetime as dt
import secrets

from sqlalchemy.orm import Session as OrmSession

from database import Key, User

# alfabeto sem caracteres ambíguos
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"

DURATIONS = [5, 7, 30, 90, 365]


def generate_code() -> str:
    """3 blocos de 4 caracteres: A7K9-M2PL-8XQ4"""
    blocks = []
    for _ in range(3):
        blocks.append("".join(secrets.choice(ALPHABET) for _ in range(4)))
    return "-".join(blocks)


def new_key(db: OrmSession, duration_days: int, note: str = "") -> Key:
    """Cria uma key nova e garante que o código é único."""
    if duration_days not in DURATIONS:
        duration_days = 7
    for _ in range(50):
        code = generate_code()
        if not db.query(Key).filter(Key.code == code).first():
            k = Key(code=code, duration_days=duration_days, note=note)
            db.add(k)
            db.commit()
            db.refresh(k)
            return k
    raise RuntimeError("Não foi possível gerar um código único")


def normalize(code: str) -> str:
    """Aceita a7k9m2pl8xq4 / A7K9 M2PL 8XQ4 / A7K9-M2PL-8XQ4."""
    clean = "".join(c for c in code.upper() if c.isalnum())
    if len(clean) != 12:
        return ""
    return f"{clean[:4]}-{clean[4:8]}-{clean[8:12]}"


def redeem(db: OrmSession, user: User, raw_code: str, lang: str = "en"):
    """Resgata a key para o usuário.

    Retorna (ok: bool, mensagem: str)
    """
    import i18n

    code = normalize(raw_code)
    if not code:
        return False, i18n.t("err_key_format", lang)

    key = db.query(Key).filter(Key.code == code).first()
    if not key:
        return False, i18n.t("err_key_notfound", lang)
    if key.used_by is not None:
        return False, i18n.t("err_key_used", lang)

    now = dt.datetime.utcnow()

    # se ele já tem uma key ativa, soma o tempo (não perde o que sobrou)
    base = user.expires_at if (user.expires_at and user.expires_at > now) else now
    user.expires_at = base + dt.timedelta(days=key.duration_days)

    key.used_by = user.id
    key.used_at = now
    user.key_id = key.id

    db.commit()
    return True, i18n.t("ok_key_activated", lang, n=key.duration_days)
