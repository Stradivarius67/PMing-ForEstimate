"""Импорт данных в проект (CSV)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api import schemas
from app.api.deps import ensure_project_access, get_current_user, get_db
from app.cache import invalidate_project
from app.connectors.csv_connector import CsvConnector, CsvValidationError
from app.models import Project, User
from app.models.enums import SourceType
from app.services.ingestion import ingest

router = APIRouter(prefix="/projects", tags=["imports"])


@router.post(
    "/{project_id}/import",
    response_model=schemas.ImportReport,
    summary="Импорт задач из CSV (тело запроса — CSV)",
)
async def import_csv(
    project_id: int,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Загружает задачи из CSV (raw body, content-type text/csv) в проект.

    Колонки по умолчанию: ``title``, ``status`` (обязательные), ``id``, ``key``,
    ``type``, ``assignee``, ``story_points``, ``sprint``, ``team``,
    ``created_at``, ``closed_at``.
    """
    ensure_project_access(db, user, project_id)
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Проект не найден")

    content = await request.body()
    if not content:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Пустое тело запроса")

    connector = CsvConnector(content)
    try:
        report = ingest(db, project, connector.fetch(), SourceType.CSV)
    except CsvValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    db.commit()
    invalidate_project(project_id)

    return schemas.ImportReport(
        created=report.created,
        updated=report.updated,
        total=report.total,
        row_errors=connector.row_errors,
    )
