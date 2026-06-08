"""Cycle time: от начала работы (IN_PROGRESS) до выполнения (DONE), в днях."""

from __future__ import annotations

from collections.abc import Iterable

from app.metrics.base import DurationStats, diff_days, done_at, started_at
from app.models import WorkItem


class CycleTimeResult(DurationStats):
    """Сводка cycle time (наследует count/mean/p50/p85/p95/values)."""


def cycle_time_days(item: WorkItem) -> float | None:
    """Cycle time одной задачи в днях.

    Требуются переход в IN_PROGRESS (старт) и последующее завершение (DONE).
    Возвращает ``None``, если работа не начиналась или не завершена.
    """
    start = started_at(item)
    end = done_at(item)
    if start is None or end is None:
        return None
    days = diff_days(start, end)
    return days if days >= 0 else None


def compute_cycle_time(items: Iterable[WorkItem]) -> CycleTimeResult:
    """Считает cycle time по задачам и агрегирует перцентили."""
    values = [d for item in items if (d := cycle_time_days(item)) is not None]
    base = DurationStats.from_values(values)
    return CycleTimeResult(
        count=base.count,
        mean=base.mean,
        p50=base.p50,
        p85=base.p85,
        p95=base.p95,
        values=base.values,
    )
