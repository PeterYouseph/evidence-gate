"""SQLAlchemy engine and session factory supporting PostgreSQL+pgvector and SQLite."""

from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from evidence_gate.db.models import Base


def build_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy 2.0 engine configured for SQLite or PostgreSQL."""
    connect_args: dict[str, object] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(database_url, future=True, pool_pre_ping=True, connect_args=connect_args)


def build_session_factory(database_url: str) -> tuple[Engine, sessionmaker[Session]]:
    """Build engine, ensure schema tables exist, and return `(engine, SessionLocal)`."""
    engine = build_engine(database_url)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return engine, factory
