"""Тесты CSV-коннектора и сохранения в БД."""

import pytest
from app.connectors.csv_connector import ColumnMapping, CsvConnector, CsvValidationError
from app.models import WorkItem
from app.models.enums import CanonicalStatus, SourceType, WorkItemType
from app.services.ingestion import get_or_create_project, ingest_from_connector
from sqlalchemy import select
from sqlalchemy.orm import Session

CSV = (
    "id,key,title,type,status,assignee,story_points,sprint,team,created_at,closed_at\n"
    "1,PM-1,Login page,story,In Progress,Alice,3,Sprint 1,Core,2026-01-01,\n"
    "2,PM-2,Fix crash,bug,Done,Bob,1,Sprint 1,Core,2026-01-02,2026-01-05\n"
    "3,PM-3,Spike,task,Backlog,,,,,2026-01-03,\n"
)


def test_fetch_parses_rows() -> None:
    connector = CsvConnector(CSV)
    items = list(connector.fetch())
    assert len(items) == 3
    assert connector.row_errors == []

    first = items[0]
    assert first.external_id == "1"
    assert first.external_key == "PM-1"
    assert first.title == "Login page"
    assert first.type == WorkItemType.STORY
    assert first.raw_status == "In Progress"
    assert first.story_points == 3.0
    assert first.assignee is not None
    assert first.assignee.name == "Alice"
    assert first.sprint_name == "Sprint 1"
    assert first.team_name == "Core"


def test_missing_required_column_raises() -> None:
    bad = "id,name\n1,foo\n"
    connector = CsvConnector(bad)
    with pytest.raises(CsvValidationError, match="обязательные колонки"):
        connector.validate()


def test_mapping_with_unknown_column_raises() -> None:
    connector = CsvConnector("title,status\nX,Done\n", ColumnMapping(sprint="missing_col"))
    with pytest.raises(CsvValidationError, match="отсутствующие колонки"):
        connector.validate()


def test_custom_mapping() -> None:
    csv_text = "Summary,State\nDo the thing,WIP\n"
    mapping = ColumnMapping(
        title="Summary",
        status="State",
        external_id=None,
        external_key=None,
        type=None,
        assignee=None,
        story_points=None,
        sprint=None,
        team=None,
        created_at=None,
        closed_at=None,
    )
    items = list(CsvConnector(csv_text, mapping).fetch())
    assert items[0].title == "Do the thing"
    assert items[0].raw_status == "WIP"


def test_row_error_collected_not_raised() -> None:
    csv_text = "id,title,status,created_at\n1,Has date,Done,not-a-date\n"
    connector = CsvConnector(csv_text)
    items = list(connector.fetch())
    assert items == []
    assert len(connector.row_errors) == 1
    assert "строка 2" in connector.row_errors[0]


def test_ingest_persists_and_normalizes(db: Session) -> None:
    project = get_or_create_project(db, key="PM", name="PM Metrics", source=SourceType.CSV)
    report = ingest_from_connector(db, project, CsvConnector(CSV))

    assert report.created == 3
    assert report.updated == 0
    assert report.total == 3

    items = db.scalars(select(WorkItem).order_by(WorkItem.external_id)).all()
    statuses = {i.external_id: i.canonical_status for i in items}
    assert statuses["1"] == CanonicalStatus.IN_PROGRESS
    assert statuses["2"] == CanonicalStatus.DONE
    assert statuses["3"] == CanonicalStatus.BACKLOG


def test_ingest_is_idempotent_upsert(db: Session) -> None:
    project = get_or_create_project(db, key="PM", source=SourceType.CSV)
    ingest_from_connector(db, project, CsvConnector(CSV))

    # Повторная загрузка с изменённым статусом одной задачи.
    updated_csv = CSV.replace("1,PM-1,Login page,story,In Progress", "1,PM-1,Login page,story,Done")
    report = ingest_from_connector(db, project, CsvConnector(updated_csv))

    assert report.created == 0
    assert report.updated == 3
    item = db.scalar(select(WorkItem).where(WorkItem.external_id == "1"))
    assert item is not None
    assert item.canonical_status == CanonicalStatus.DONE
    # Дубликатов не появилось.
    assert len(db.scalars(select(WorkItem)).all()) == 3
