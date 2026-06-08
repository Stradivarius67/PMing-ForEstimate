"""Planned vs Actual: закоммиченный объём спринта против выполненного."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.metrics.base import is_done
from app.models import Sprint, WorkItem


@dataclass
class PlannedVsActual:
    """Плановый и фактический объём спринта."""

    sprint_id: int | None
    sprint_name: str
    planned_points: float
    completed_points: float
    planned_count: int
    completed_count: int

    @property
    def completion_rate(self) -> float | None:
        """Доля выполненных story points (0..1) или ``None`` при нулевом плане."""
        if self.planned_points == 0:
            return None
        return self.completed_points / self.planned_points


def compute_planned_vs_actual(
    items: Iterable[WorkItem], sprints: Iterable[Sprint]
) -> list[PlannedVsActual]:
    """Считает план/факт по каждому спринту.

    Plan — все задачи, привязанные к спринту; Actual — завершённые из них.
    """
    items = list(items)
    result: list[PlannedVsActual] = []
    for sprint in sprints:
        planned = [i for i in items if i.sprint_id == sprint.id]
        completed = [i for i in planned if is_done(i)]
        result.append(
            PlannedVsActual(
                sprint_id=sprint.id,
                sprint_name=sprint.name,
                planned_points=float(sum((i.story_points or 0.0) for i in planned)),
                completed_points=float(sum((i.story_points or 0.0) for i in completed)),
                planned_count=len(planned),
                completed_count=len(completed),
            )
        )
    return result
