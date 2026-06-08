"""Тесты фоновой синхронизации (очередь Redis + job)."""

from collections.abc import Iterator
from contextlib import contextmanager

import app.tasks.sync as sync_module
import fakeredis
import pytest
from app.db.base import Base
from app.models import Project, WorkItem
from app.models.enums import CanonicalStatus, SourceType
from app.tasks.queue import enqueue_sync, get_queue
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

CSV = "id,title,status\n" "1,Login page,In Progress\n" "2,Fix crash,Done\n"


@pytest.fixture
def sqlite_sessions(monkeypatch: pytest.MonkeyPatch) -> sessionmaker:
    """Подменяет session_scope в job на изолированную SQLite-БД."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    @contextmanager
    def scope() -> Iterator[Session]:
        db = factory()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    monkeypatch.setattr(sync_module, "session_scope", scope)
    return factory


def test_job_syncs_csv_into_db(sqlite_sessions: sessionmaker) -> None:
    result = sync_module.sync_connector_job(
        source=SourceType.CSV,
        project_key="PM",
        params={"content": CSV},
        project_name="PM Metrics",
    )

    assert result["created"] == 2
    assert result["total"] == 2
    assert result["source"] == "csv"

    with sqlite_sessions() as db:
        items = db.scalars(select(WorkItem).order_by(WorkItem.external_id)).all()
        assert {i.canonical_status for i in items} == {
            CanonicalStatus.IN_PROGRESS,
            CanonicalStatus.DONE,
        }
        assert db.scalar(select(Project).where(Project.key == "PM")) is not None


def test_unknown_source_raises(sqlite_sessions: sessionmaker) -> None:
    # MANUAL не имеет зарегистрированного коннектора.
    with pytest.raises(ValueError, match="Нет коннектора"):
        sync_module.sync_connector_job(source=SourceType.MANUAL, project_key="PM", params={})


def test_enqueue_runs_through_queue(sqlite_sessions: sessionmaker) -> None:
    """enqueue_sync на синхронной очереди (fakeredis) выполняет job сразу."""
    fake = fakeredis.FakeStrictRedis()
    queue = get_queue(fake, is_async=False)

    job = enqueue_sync(
        SourceType.CSV, "PM", {"content": CSV}, project_name="PM Metrics", queue=queue
    )

    assert job.get_status() == "finished"
    with sqlite_sessions() as db:
        assert len(db.scalars(select(WorkItem)).all()) == 2
