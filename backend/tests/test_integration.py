"""Сквозной интеграционный тест ключевого сценария через реальный API."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

CSV = (
    "id,title,status,type,story_points,sprint,created_at,closed_at\n"
    "1,Login,Done,story,3,Sprint 1,2026-01-01,2026-01-04\n"
    "2,Crash,Done,bug,2,Sprint 1,2026-01-02,2026-01-03\n"
    "3,Spike,In Progress,task,5,Sprint 1,2026-01-03,\n"
)


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db() -> Iterator[Session]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(get_settings(), "cache_enabled", False)
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_full_scenario(api: TestClient) -> None:
    # 1. Регистрация и вход.
    api.post("/auth/register", json={"email": "pm@pm.local", "password": "supersecret"})
    token = api.post(
        "/auth/login", json={"email": "pm@pm.local", "password": "supersecret"}
    ).json()["access_token"]
    auth = {"Authorization": f"Bearer {token}"}

    # 2. Создание проекта (пользователь становится владельцем).
    project = api.post("/projects", json={"key": "PM", "name": "PM Metrics"}, headers=auth).json()
    pid = project["id"]

    # 3. Импорт CSV.
    imported = api.post(
        f"/projects/{pid}/import",
        content=CSV.encode("utf-8"),
        headers={**auth, "Content-Type": "text/csv"},
    )
    assert imported.status_code == 200
    report = imported.json()
    assert report["created"] == 3
    assert report["row_errors"] == []

    # 4. Метрики отражают импортированные данные.
    lead = api.get("/metrics/lead-time", params={"project_id": pid}, headers=auth).json()
    assert lead["count"] == 2  # две завершённые задачи
    assert lead["p50"] is not None

    velocity = api.get("/metrics/velocity", params={"project_id": pid}, headers=auth).json()
    assert velocity[0]["completed_points"] == 5.0  # 3 + 2

    defect = api.get("/metrics/defect-rate", params={"project_id": pid}, headers=auth).json()
    assert defect["total"] == 3
    assert defect["defects"] == 1

    # 5. Создание и загрузка дашборда-пресета.
    dash = api.post(
        "/dashboards",
        json={
            "name": "Main",
            "project_id": pid,
            "config": {"widgets": [{"id": "w1", "type": "lead_time", "params": {}}]},
        },
        headers=auth,
    )
    assert dash.status_code == 201
    listed = api.get("/dashboards", headers=auth).json()
    assert any(d["name"] == "Main" for d in listed)


def test_import_requires_access(api: TestClient) -> None:
    # Чужой пользователь без доступа к проекту не может импортировать.
    api.post("/auth/register", json={"email": "owner@pm.local", "password": "supersecret"})
    owner_token = api.post(
        "/auth/login", json={"email": "owner@pm.local", "password": "supersecret"}
    ).json()["access_token"]
    pid = api.post(
        "/projects",
        json={"key": "OWN", "name": "Owned"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()["id"]

    api.post("/auth/register", json={"email": "stranger@pm.local", "password": "supersecret"})
    stranger_token = api.post(
        "/auth/login", json={"email": "stranger@pm.local", "password": "supersecret"}
    ).json()["access_token"]

    resp = api.post(
        f"/projects/{pid}/import",
        content=CSV.encode("utf-8"),
        headers={"Authorization": f"Bearer {stranger_token}", "Content-Type": "text/csv"},
    )
    assert resp.status_code == 403
