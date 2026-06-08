"""Общие фикстуры тестов."""

from collections.abc import Iterator

import app.models  # noqa: F401  (регистрация моделей в Base.metadata)
import pytest
from app.db.base import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def db() -> Iterator[Session]:
    """Изолированная in-memory SQLite-сессия с созданной схемой."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()
