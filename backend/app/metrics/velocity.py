"""Velocity по спринтам: завершённые story points и количество задач."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.metrics.base import is_done
from app.models import Sprint, WorkItem


@dataclass
class SprintVelocity:
    """Velocity одного спринта."""

    sprint_id: int | None
    sprint_name: str
    completed_points: float
    completed_count: int


def compute_velocity(items: Iterable[WorkItem], sprints: Iterable[Sprint]) -> list[SprintVelocity]:
    """Считает velocity для каждого спринта по завершённым задачам.

    Учитываются только задачи в статусе DONE, привязанные к спринту.
    Порядок результата соответствует порядку ``sprints``.
    """
    items = list(items)
    result: list[SprintVelocity] = []
    for sprint in sprints:
        done_items = [i for i in items if i.sprint_id == sprint.id and is_done(i)]
        points = sum((i.story_points or 0.0) for i in done_items)
        result.append(
            SprintVelocity(
                sprint_id=sprint.id,
                sprint_name=sprint.name,
                completed_points=float(points),
                completed_count=len(done_items),
            )
        )
    return result
