"""Тесты API: эндпоинты метрик и CRUD дашбордов (cache отключён)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime

import pytest
from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import Member, Project, Sprint, StatusTransition, Team, User, WorkItem
from app.models.enums import CanonicalStatus, SourceType, WorkItemType
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def _day(n: int) -> datetime:
    return datetime(2026, 1, n)


def _seed(db: Session) -> Project:
    project = Project(key="PM", name="PM Metrics", source=SourceType.CSV)
    db.add(project)
    db.flush()
    team = Team(project_id=project.id, name="Core")
    db.add(team)
    db.flush()
    member = Member(name="Alice", team_id=team.id)
    db.add(member)
    db.flush()
    sprint = Sprint(
        project_id=project.id,
        name="Sprint 1",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
    )
    db.add(sprint)
    db.flush()
    db.add_all(
        [
            WorkItem(
                project_id=project.id,
                sprint_id=sprint.id,
                team_id=team.id,
                assignee_id=member.id,
                source=SourceType.CSV,
                title="Done story",
                raw_status="Done",
                canonical_status=CanonicalStatus.DONE,
                type=WorkItemType.STORY,
                story_points=5,
                created_at=_day(1),
                transitions=[
                    StatusTransition(
                        to_status="in_progress",
                        to_canonical=CanonicalStatus.IN_PROGRESS,
                        transitioned_at=_day(2),
                    ),
                    StatusTransition(
                        to_status="done",
                        to_canonical=CanonicalStatus.DONE,
                        transitioned_at=_day(4),
                    ),
                ],
            ),
            WorkItem(
                project_id=project.id,
                sprint_id=sprint.id,
                team_id=team.id,
                assignee_id=member.id,
                source=SourceType.CSV,
                title="Bug WIP",
                raw_status="In Progress",
                canonical_status=CanonicalStatus.IN_PROGRESS,
                type=WorkItemType.BUG,
                story_points=3,
                created_at=_day(2),
            ),
        ]
    )
    db.commit()
    return project


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[TestClient, Session]]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db() -> Iterator[Session]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    # Аутентификацию подменяем суперпользователем (доступ без членства).
    test_user = User(email="test@pm.local", hashed_password="x", is_superuser=True)
    test_user.id = 1

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: test_user
    monkeypatch.setattr(get_settings(), "cache_enabled", False)

    seed_session = TestingSession()
    _seed(seed_session)
    seed_session.close()

    with TestClient(app) as test_client:
        yield test_client, TestingSession()

    app.dependency_overrides.clear()


# --------------------------------------------------------------------------- #
# metrics endpoints
# --------------------------------------------------------------------------- #


def test_lead_time_endpoint(client: tuple[TestClient, Session]) -> None:
    api, db = client
    project = db.query(Project).first()
    resp = api.get("/metrics/lead-time", params={"project_id": project.id})
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 1
    assert body["p50"] == 3.0


def test_velocity_endpoint(client: tuple[TestClient, Session]) -> None:
    api, db = client
    project = db.query(Project).first()
    resp = api.get("/metrics/velocity", params={"project_id": project.id})
    assert resp.status_code == 200
    data = resp.json()
    assert data[0]["completed_points"] == 5.0
    assert data[0]["completed_count"] == 1


def test_burndown_endpoint(client: tuple[TestClient, Session]) -> None:
    api, db = client
    sprint = db.query(Sprint).first()
    resp = api.get("/metrics/burndown", params={"sprint_id": sprint.id})
    assert resp.status_code == 200
    points = resp.json()
    assert len(points) == 5
    assert points[0]["remaining"] == 8.0


def test_sla_endpoint_requires_target_days(client: tuple[TestClient, Session]) -> None:
    api, db = client
    project = db.query(Project).first()
    missing = api.get("/metrics/sla", params={"project_id": project.id})
    assert missing.status_code == 422

    ok = api.get("/metrics/sla", params={"project_id": project.id, "target_days": 2})
    assert ok.status_code == 200
    assert ok.json()["breached"] == 1


def test_metrics_filter_by_team(client: tuple[TestClient, Session]) -> None:
    api, db = client
    project = db.query(Project).first()
    resp = api.get(
        "/metrics/defect-rate",
        params={"project_id": project.id, "team_id": 999},  # несуществующая команда
    )
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


def test_missing_project_id_returns_422(client: tuple[TestClient, Session]) -> None:
    api, _ = client
    assert api.get("/metrics/lead-time").status_code == 422


# --------------------------------------------------------------------------- #
# dashboards CRUD
# --------------------------------------------------------------------------- #


def test_dashboard_crud(client: tuple[TestClient, Session]) -> None:
    api, _ = client

    config = {
        "widgets": [
            {"id": "w1", "type": "lead_time", "params": {}},
            {"id": "w2", "type": "sla", "params": {"target_days": 3, "include_open": False}},
        ]
    }
    created = api.post("/dashboards", json={"name": "Team board", "config": config})
    assert created.status_code == 201
    dash = created.json()
    dash_id = dash["id"]
    assert dash["name"] == "Team board"
    assert dash["config"]["widgets"][1]["type"] == "sla"
    assert dash["config"]["widgets"][1]["params"]["target_days"] == 3

    listed = api.get("/dashboards")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    fetched = api.get(f"/dashboards/{dash_id}")
    assert fetched.status_code == 200

    updated = api.put(f"/dashboards/{dash_id}", json={"name": "Renamed"})
    assert updated.status_code == 200
    assert updated.json()["name"] == "Renamed"
    assert len(updated.json()["config"]["widgets"]) == 2  # не затёрт

    deleted = api.delete(f"/dashboards/{dash_id}")
    assert deleted.status_code == 204
    assert api.get(f"/dashboards/{dash_id}").status_code == 404


def test_dashboard_rejects_unknown_widget_type(client: tuple[TestClient, Session]) -> None:
    api, _ = client
    bad = {"name": "X", "config": {"widgets": [{"id": "w1", "type": "not_a_widget"}]}}
    assert api.post("/dashboards", json=bad).status_code == 422


def test_widget_catalog(client: tuple[TestClient, Session]) -> None:
    api, _ = client
    resp = api.get("/dashboards/widget-catalog")
    assert resp.status_code == 200
    catalog = resp.json()
    types = {item["type"] for item in catalog}
    assert {"lead_time", "velocity", "sla", "burndown"} <= types
    sla = next(item for item in catalog if item["type"] == "sla")
    param_names = {p["name"] for p in sla["params"]}
    assert "target_days" in param_names


def test_openapi_lists_endpoints(client: tuple[TestClient, Session]) -> None:
    api, _ = client
    schema = api.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert "/metrics/lead-time" in paths
    assert "/dashboards" in paths


def test_readiness_reports_database_up(client: tuple[TestClient, Session]) -> None:
    api, _ = client
    resp = api.get("/health/ready")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ready"
    assert body["checks"]["database"] is True
