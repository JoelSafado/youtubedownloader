"""Modelos e conexão com o banco.

4 tabelas:
  users   -> quem usa o site
  keys    -> códigos de ativação (7 dias / 5 dias / 30 dias)
  sessions-> logins (opcional, para auditoria)
"""
import datetime as dt

from sqlalchemy import (Boolean, Column, DateTime, ForeignKey, Integer,
                        String, create_engine)
from sqlalchemy.orm import declarative_base, sessionmaker

import config

connect_args = {}
if not config.IS_POSTGRES:
    connect_args = {"check_same_thread": False}

engine = create_engine(
    config.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,   # Railway derruba conexão ociosa; isso reabre
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(40), unique=True, nullable=False, index=True)
    email = Column(String(160), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    is_banned = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow, nullable=False)
    last_login = Column(DateTime, nullable=True)

    # chave ativa atual (FK para keys.id)
    key_id = Column(Integer, ForeignKey("keys.id"), nullable=True)

    # quando o acesso expira (preenchido ao resgatar a key)
    expires_at = Column(DateTime, nullable=True)


class Key(Base):
    __tablename__ = "keys"

    id = Column(Integer, primary_key=True)
    code = Column(String(32), unique=True, nullable=False, index=True)
    duration_days = Column(Integer, nullable=False)
    used_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow, nullable=False)
    note = Column(String(120), nullable=True)


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow, nullable=False)
    ip = Column(String(60), nullable=True)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
