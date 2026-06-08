"""Job фоновой синхронизации: коннектор -> ingest -> БД."""

from __future__ import annotations

from typing import Any

from app.cache import invalidate_project
from app.connectors.base import CONNECTOR_REGISTRY
from app.db.session import session_scope
from app.models.enums import SourceType
from app.services.ingestion import get_or_create_project, ingest_from_connector

# Импорт пакета коннекторов наполняет CONNECTOR_REGISTRY (side-effect).
import app.connectors  # noqa: F401  isort:skip


def sync_connector_job(
    source: SourceType | str,
    project_key: str,
    params: dict[str, Any],
    project_name: str | None = None,
) -> dict[str, Any]:
    """Создаёт коннектор по источнику, загружает данные и сохраняет их.

    Выполняется в процессе RQ-воркера. Возвращает сериализуемую сводку отчёта
    (число созданных/обновлённых элементов и ошибки), чтобы её можно было
    прочитать из результата задачи.
    """
    source = SourceType(source)
    connector_cls = CONNECTOR_REGISTRY.get(source)
    if connector_cls is None:
        raise ValueError(f"Нет коннектора для источника {source.value!r}")

    connector = connector_cls(**params)

    with session_scope() as db:
        project = get_or_create_project(db, key=project_key, name=project_name, source=source)
        report = ingest_from_connector(db, project, connector)
        project_id = project.id
        result = {
            "source": source.value,
            "project_key": project_key,
            "created": report.created,
            "updated": report.updated,
            "total": report.total,
            "errors": report.errors,
        }

    # Данные изменились — сбрасываем кеш агрегатов проекта (best-effort).
    invalidate_project(project_id)
    return result
