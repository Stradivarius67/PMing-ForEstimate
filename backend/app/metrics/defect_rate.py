"""Defect rate: доля/количество дефектов в наборе задач (релиз или период)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.models import WorkItem
from app.models.enums import WorkItemType


@dataclass
class DefectRate:
    """Сводка по дефектам."""

    total: int
    defects: int

    @property
    def rate(self) -> float | None:
        """Доля дефектов (0..1) или ``None`` при пустом наборе."""
        if self.total == 0:
            return None
        return self.defects / self.total


def compute_defect_rate(
    items: Iterable[WorkItem], *, defect_type: WorkItemType = WorkItemType.BUG
) -> DefectRate:
    """Считает долю дефектов среди задач.

    По умолчанию дефектом считается задача типа ``BUG``.
    """
    total = 0
    defects = 0
    for item in items:
        total += 1
        if item.type == defect_type:
            defects += 1
    return DefectRate(total=total, defects=defects)
