"""Burndown спринта: остаток работы по дням относительно идеальной линии."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

from app.metrics.base import done_at, to_naive_utc
from app.models import Sprint, WorkItem


@dataclass
class BurndownPoint:
    """Точка burndown на конкретный день."""

    day: date
    remaining: float
    completed: float
    ideal: float


def _item_measure(item: WorkItem, use_points: bool) -> float:
    if use_points:
        return float(item.story_points or 0.0)
    return 1.0


def _done_date(item: WorkItem) -> date | None:
    moment = done_at(item)
    return to_naive_utc(moment).date() if moment is not None else None


def compute_burndown(
    sprint: Sprint, items: Iterable[WorkItem], *, use_points: bool = True
) -> list[BurndownPoint]:
    """Строит burndown по дням спринта.

    Объём (scope) — суммарные story points (или количество задач при
    ``use_points=False``) задач спринта. На каждый день остаток =
    scope − выполнено к этому дню включительно. Идеальная линия — равномерное
    списание scope от первого до последнего дня.

    Возвращает пустой список, если у спринта не заданы даты.
    """
    if sprint.start_date is None or sprint.end_date is None:
        return []
    if sprint.end_date < sprint.start_date:
        return []

    sprint_items = [i for i in items if i.sprint_id == sprint.id]
    scope = sum(_item_measure(i, use_points) for i in sprint_items)

    done_dates = [
        (d, _item_measure(i, use_points)) for i in sprint_items if (d := _done_date(i)) is not None
    ]

    total_days = (sprint.end_date - sprint.start_date).days
    points: list[BurndownPoint] = []
    for offset in range(total_days + 1):
        current = sprint.start_date + timedelta(days=offset)
        completed = sum(measure for d, measure in done_dates if d <= current)
        remaining = scope - completed
        ideal = scope if total_days == 0 else scope * (1 - offset / total_days)
        points.append(
            BurndownPoint(
                day=current,
                remaining=float(remaining),
                completed=float(completed),
                ideal=float(ideal),
            )
        )
    return points
