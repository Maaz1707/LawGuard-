from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


ROOT = Path(__file__).resolve().parents[2]


class Base(DeclarativeBase):
    pass


def database_url() -> str:
    return os.environ.get("LAWGUARD_DATABASE_URL", f"sqlite:///{ROOT / 'datasets/annotations/lawguard_phase3.sqlite'}")


def build_engine(url: str | None = None):
    value = url or database_url()
    connect_args = {"check_same_thread": False} if value.startswith("sqlite") else {}
    engine = create_engine(value, future=True, pool_pre_ping=True, connect_args=connect_args)
    if value.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(connection, _):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()
    return engine


ENGINE = build_engine()
SessionLocal = sessionmaker(bind=ENGINE, autoflush=False, expire_on_commit=False, future=True)


def initialize_database(engine=ENGINE) -> None:
    from services.api import models  # noqa: F401
    Base.metadata.create_all(engine)


def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def transaction(session):
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise

