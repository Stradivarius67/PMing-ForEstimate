"""Lead time: от создания задачи до её выполнения (в днях) + перцентили."""

from __future__ import annotations

from collections.abc import Iterable

from app.metrics.base import DurationStats, created_at, diff_days, done_at, is_done
from app.models import WorkItem


class LeadTimeResult(DurationStats):
    """Сводка lead time (наследует count/mean/p50/p85/p95/values)."""


def lead_time_days(item: WorkItem) -> float | None:
    """Lead time одной задачи в днях или ``None``, если она не завершена."""
    if not is_done(item):
        return None
    start = created_at(item)
    end = done_at(item)
    if start is None or end is None:
        return None
    days = diff_days(start, end)
    return days if days >= 0 else None


def compute_lead_time(items: Iterable[WorkItem]) -> LeadTimeResult:
    """Считает lead time по завершённым задачам и агрегирует перцентили."""
    values = [d for item in items if (d := lead_time_days(item)) is not None]
    base = DurationStats.from_values(values)
    return LeadTimeResult(
        count=base.count,
        mean=base.mean,
        p50=base.p50,
        p85=base.p85,
        p95=base.p95,
        values=base.values,
    )
