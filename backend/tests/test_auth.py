"""Тесты аутентификации (JWT) и разграничения доступа по проектам."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import Project
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[TestClient, sessionmaker]]:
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
    with TestClient(app) as test_client:
        yield test_client, TestingSession
    app.dependency_overrides.clear()


def _register_and_login(api: TestClient, email: str = "a@pm.local") -> str:
    api.post("/auth/register", json={"email": email, "password": "supersecret"})
    resp = api.post("/auth/login", json={"email": email, "password": "supersecret"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_password_hashing_roundtrip() -> None:
    h = hash_password("supersecret")
    assert verify_password("supersecret", h)
    assert not verify_password("wrong", h)


def test_register_duplicate_email(client: tuple[TestClient, sessionmaker]) -> None:
    api, _ = client
    first = api.post("/auth/register", json={"email": "dup@pm.local", "password": "supersecret"})
    assert first.status_code == 201
    second = api.post("/auth/register", json={"email": "dup@pm.local", "password": "supersecret"})
    assert second.status_code == 400


def test_me_requires_token(client: tuple[TestClient, sessionmaker]) -> None:
    api, _ = client
    assert api.get("/auth/me").status_code in (401, 403)

    token = _register_and_login(api)
    me = api.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "a@pm.local"


def test_metrics_require_auth(client: tuple[TestClient, sessionmaker]) -> None:
    api, _ = client
    assert api.get("/metrics/lead-time", params={"project_id": 1}).status_code in (401, 403)


def test_project_access_control(client: tuple[TestClient, sessionmaker]) -> None:
    api, SessionLocal = client
    token = _register_and_login(api)
    auth = {"Authorization": f"Bearer {token}"}

    # Пользователь создаёт проект -> становится владельцем -> есть доступ.
    created = api.post("/projects", json={"key": "MINE", "name": "Mine"}, headers=auth)
    assert created.status_code == 201
    project_id = created.json()["id"]

    ok = api.get("/metrics/lead-time", params={"project_id": project_id}, headers=auth)
    assert ok.status_code == 200

    # Чужой проект без членства -> 403.
    with SessionLocal() as db:
        other = Project(key="OTHER", name="Other")
        db.add(other)
        db.commit()
        other_id = other.id

    forbidden = api.get("/metrics/lead-time", params={"project_id": other_id}, headers=auth)
    assert forbidden.status_code == 403

    # Список проектов содержит только свой.
    projects = api.get("/projects", headers=auth).json()
    keys = {p["key"] for p in projects}
    assert keys == {"MINE"}
