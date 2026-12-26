

"""SQLAlchemy database engine and session management for Neon Postgres (with SQLite fallback)."""

from __future__ import annotations

import os
from collections.abc import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()


def normalize_database_url(raw_url: str | None) -> str:
    """Normalize Neon postgres:// / postgresql:// URLs to SQLAlchemy's postgresql+psycopg:// driver."""
    if not raw_url or not raw_url.strip():
        return "sqlite:///./twiggy_local.db"
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


DATABASE_URL = normalize_database_url(os.environ.get("DATABASE_URL"))

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
_engine_kwargs: dict = {"pool_pre_ping": True, "connect_args": _connect_args}
if not DATABASE_URL.startswith("sqlite"):
    # Neon serverless Postgres works best with pool_recycle
    _engine_kwargs["pool_recycle"] = 300

engine = create_engine(DATABASE_URL, **_engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
