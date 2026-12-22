"""Configuração central do YTDown Auth.

Todas as variáveis sensíveis vêm do ambiente (Railway).
Em desenvolvimento, caem em defaults seguros.
"""
import os

# ---------------------------------------------------------------- segredo
# Em produção (Railway) isso DEVE ser configurado nas variáveis de ambiente.
SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-troque-em-producao-1234567890")
ALGORITHM = "HS256"
TOKEN_HOURS = 24 * 7  # token de login dura 7 dias

# ---------------------------------------------------------------- admin
ADMIN_USER = os.getenv("ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("ADMIN_PASS", "admin123")

# ---------------------------------------------------------------- banco
DATABASE_URL = os.getenv("DATABASE_URL", "")
if DATABASE_URL.startswith("postgres://"):
    # Railway às vezes entrega postgres:// (antigo). SQLAlchemy quer postgresql://
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
if not DATABASE_URL:
    DATABASE_URL = "sqlite:///./ytdown.db"

IS_POSTGRES = DATABASE_URL.startswith("postgresql")

# ---------------------------------------------------------------- app
APP_NAME = "YouTube Downloader"
# Link do site que aparece no app desktop
PUBLIC_URL = os.getenv("PUBLIC_URL", "http://127.0.0.1:8000")
