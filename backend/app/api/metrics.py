"""Эндпоинты метрик с фильтрами (проект, период, команда, спринт).

Результаты кешируются в Redis (агрегаты), ключ зависит от метрики, проекта и
набора фильтров. При недоступности Redis значения считаются напрямую.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import cache
from app.api import schemas
from app.api.deps import (
    MetricFilters,
    ensure_project_access,
    get_current_user,
    get_db,
    verified_filters,
)
from app.metrics import service
from app.metrics.sla import SlaConfig
from app.models import Sprint, User

router = APIRouter(prefix="/metrics", tags=["metrics"])


def _cached(metric: str, filters: MetricFilters, extra: dict[str, Any], compute: Callable[[], Any]):
    """Кеширует JSON-сериализуемый результат метрики по ключу из фильтров."""
    key = cache.build_key(metric, filters.project_id, {**filters.cache_params(), **extra})
    return cache.cached(key, compute)


@router.get("/lead-time", response_model=schemas.DurationStatsOut)
def lead_time(filters: MetricFilters = Depends(verified_filters), db: Session = Depends(get_db)):
    def compute() -> dict[str, Any]:
        result = service.lead_time(
            db,
            filters.project_id,
            team_id=filters.team_id,
            sprint_id=filters.sprint_id,
            date_from=filters.date_from,
            date_to=filters.date_to,
        )
        return schemas.DurationStatsOut.from_stats(result).model_dump(mode="json")

    return _cached("lead_time", filters, {}, compute)


@router.get("/cycle-time", response_model=schemas.DurationStatsOut)
def cycle_time(filters: MetricFilters = Depends(verified_filters), db: Session = Depends(get_db)):
    def compute() -> dict[str, Any]:
        result = service.cycle_time(
            db,
            filters.project_id,
            team_id=filters.team_id,
            sprint_id=filters.sprint_id,
            date_from=filters.date_from,
            date_to=filters.date_to,
        )
        return schemas.DurationStatsOut.from_stats(result).model_dump(mode="json")

    return _cached("cycle_time", filters, {}, compute)


@router.get("/velocity", response_model=list[schemas.SprintVelocityOut])
def velocity(filters: MetricFilters = Depends(verified_filters), db: Session = Depends(get_db)):
    def compute() -> list[dict[str, Any]]:
        result = service.velocity(
            db, filters.project_id, team_id=filters.team_id, sprint_id=filters.sprint_id
        )
        return [schemas.SprintVelocityOut.from_obj(v).model_dump(mode="json") for v in result]

    return _cached("velocity", filters, {}, compute)


@router.get("/burndown", response_model=list[schemas.BurndownPointOut])
def burndown(
    sprint_id: int = Query(..., description="ID спринта"),
    use_points: bool = Query(True, description="Считать по story points (иначе по числу задач)"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Доступ проверяем через проект спринта.
    sprint = db.get(Sprint, sprint_id)
    if sprint is not None:
        ensure_project_access(db, user, sprint.project_id)
    # burndown привязан к спринту, поэтому собственный кеш-ключ (по sprint_id).
    key = cache.build_key("burndown", sprint_id, {"use_points": use_points})

    def compute() -> list[dict[str, Any]]:
        result = service.burndown(db, sprint_id, use_points=use_points)
        return [schemas.BurndownPointOut.from_obj(p).model_dump(mode="json") for p in result]

    return cache.cached(key, compute)


@router.get("/planned-vs-actual", response_model=list[schemas.PlannedVsActualOut])
def planned_vs_actual(
    filters: MetricFilters = Depends(verified_filters), db: Session = Depends(get_db)
):
    def compute() -> list[dict[str, Any]]:
        result = service.planned_vs_actual(
            db, filters.project_id, team_id=filters.team_id, sprint_id=filters.sprint_id
        )
        return [schemas.PlannedVsActualOut.from_obj(p).model_dump(mode="json") for p in result]

    return _cached("planned_vs_actual", filters, {}, compute)


@router.get("/defect-rate", response_model=schemas.DefectRateOut)
def defect_rate(filters: MetricFilters = Depends(verified_filters), db: Session = Depends(get_db)):
    def compute() -> dict[str, Any]:
        result = service.defect_rate(
            db,
            filters.project_id,
            team_id=filters.team_id,
            sprint_id=filters.sprint_id,
            date_from=filters.date_from,
            date_to=filters.date_to,
        )
        return schemas.DefectRateOut.from_obj(result).model_dump(mode="json")

    return _cached("defect_rate", filters, {}, compute)


@router.get("/sla", response_model=schemas.SlaResultOut)
def sla(
    filters: MetricFilters = Depends(verified_filters),
    target_days: float = Query(..., gt=0, description="Целевой порог SLA в днях"),
    include_open: bool = Query(False, description="Учитывать незавершённые (просроченные) задачи"),
    db: Session = Depends(get_db),
):
    def compute() -> dict[str, Any]:
        config = SlaConfig(default_target_days=target_days, include_open=include_open)
        result = service.sla(
            db,
            filters.project_id,
            config,
            team_id=filters.team_id,
            sprint_id=filters.sprint_id,
            date_from=filters.date_from,
            date_to=filters.date_to,
        )
        return schemas.SlaResultOut.from_obj(result).model_dump(mode="json")

    return _cached(
        "sla", filters, {"target_days": target_days, "include_open": include_open}, compute
    )


@router.get("/team-load", response_model=list[schemas.MemberLoadOut])
def team_load(filters: MetricFilters = Depends(verified_filters), db: Session = Depends(get_db)):
    def compute() -> list[dict[str, Any]]:
        result = service.team_load(db, filters.project_id, team_id=filters.team_id)
        return [schemas.MemberLoadOut.from_obj(m).model_dump(mode="json") for m in result]

    return _cached("team_load", filters, {}, compute)
