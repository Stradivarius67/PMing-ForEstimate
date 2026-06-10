"""CRUD-эндпоинты конфигураций дашбордов (с разграничением доступа)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import schemas
from app.api.deps import ensure_project_access, get_current_user, get_db
from app.api.schemas import WIDGET_CATALOG
from app.models import Dashboard, ProjectMember, User

router = APIRouter(prefix="/dashboards", tags=["dashboards"])


@router.get("/widget-catalog", response_model=list[schemas.WidgetCatalogItem])
def widget_catalog():
    """Каталог доступных виджетов и их параметров — для UI-конструктора."""
    return WIDGET_CATALOG


def _accessible_project_ids(db: Session, user: User) -> set[int]:
    rows = db.scalars(
        select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)
    ).all()
    return set(rows)


def _get_with_access(db: Session, user: User, dashboard_id: int) -> Dashboard:
    dashboard = db.get(Dashboard, dashboard_id)
    if dashboard is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Дашборд не найден")
    if dashboard.project_id is not None:
        ensure_project_access(db, user, dashboard.project_id)
    return dashboard


@router.get("", response_model=list[schemas.DashboardOut])
def list_dashboards(
    project_id: int | None = Query(None, description="Фильтр по проекту"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Dashboard).order_by(Dashboard.id)
    if project_id is not None:
        ensure_project_access(db, user, project_id)
        stmt = stmt.where(Dashboard.project_id == project_id)
    elif not user.is_superuser:
        # Глобальные дашборды (project_id IS NULL) + проекты пользователя.
        accessible = _accessible_project_ids(db, user)
        stmt = stmt.where((Dashboard.project_id.is_(None)) | (Dashboard.project_id.in_(accessible)))
    return list(db.scalars(stmt).all())


@router.post("", response_model=schemas.DashboardOut, status_code=status.HTTP_201_CREATED)
def create_dashboard(
    payload: schemas.DashboardCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.project_id is not None:
        ensure_project_access(db, user, payload.project_id)
    dashboard = Dashboard(
        name=payload.name,
        project_id=payload.project_id,
        config=payload.config.model_dump(),
    )
    db.add(dashboard)
    db.commit()
    db.refresh(dashboard)
    return dashboard


@router.get("/{dashboard_id}", response_model=schemas.DashboardOut)
def get_dashboard(
    dashboard_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_with_access(db, user, dashboard_id)


@router.put("/{dashboard_id}", response_model=schemas.DashboardOut)
def update_dashboard(
    dashboard_id: int,
    payload: schemas.DashboardUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dashboard = _get_with_access(db, user, dashboard_id)
    if payload.name is not None:
        dashboard.name = payload.name
    if payload.config is not None:
        dashboard.config = payload.config.model_dump()
    db.commit()
    db.refresh(dashboard)
    return dashboard


@router.delete("/{dashboard_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dashboard(
    dashboard_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dashboard = _get_with_access(db, user, dashboard_id)
    db.delete(dashboard)
    db.commit()
