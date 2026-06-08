"""Общие зависимости FastAPI: сессия БД и фильтры метрик."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from fastapi import Query

from app.db.session import get_db  # re-export для роутеров

__all__ = ["get_db", "MetricFilters", "common_filters"]


@dataclass
class MetricFilters:
    """Общие фильтры запросов метрик."""

    project_id: int
    team_id: int | None = None
    sprint_id: int | None = None
    date_from: date | None = None
    date_to: date | None = None

    def cache_params(self) -> dict[str, object]:
        """Параметры фильтра для ключа кеша (без project_id — он в ключе отдельно)."""
        return {
            "team_id": self.team_id,
            "sprint_id": self.sprint_id,
            "date_from": self.date_from,
            "date_to": self.date_to,
        }


def common_filters(
    project_id: int = Query(..., description="ID проекта"),
    team_id: int | None = Query(None, description="ID команды"),
    sprint_id: int | None = Query(None, description="ID спринта"),
    date_from: date | None = Query(None, description="Начало периода (по дате создания задачи)"),
    date_to: date | None = Query(None, description="Конец периода (по дате создания задачи)"),
) -> MetricFilters:
    return MetricFilters(
        project_id=project_id,
        team_id=team_id,
        sprint_id=sprint_id,
        date_from=date_from,
        date_to=date_to,
    )
