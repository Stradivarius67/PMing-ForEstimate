"""Общие хелперы движка метрик: перцентили и работа со временем/переходами."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.models import WorkItem
from app.models.enums import CanonicalStatus

SECONDS_PER_DAY = 86_400.0


@dataclass
class DurationStats:
    """Сводка по набору длительностей (в днях): количество, среднее, перцентили."""

    count: int = 0
    mean: float | None = None
    p50: float | None = None
    p85: float | None = None
    p95: float | None = None
    values: list[float] = field(default_factory=list)

    @classmethod
    def from_values(cls, values: list[float]) -> DurationStats:
        ordered = sorted(values)
        if not ordered:
            return cls()
        return cls(
            count=len(ordered),
            mean=sum(ordered) / len(ordered),
            p50=percentile(ordered, 50),
            p85=percentile(ordered, 85),
            p95=percentile(ordered, 95),
            values=ordered,
        )


def percentile(values: list[float], p: float) -> float | None:
    """Перцентиль методом линейной интерполяции (как numpy ``method='linear'``).

    ``p`` задаётся в диапазоне 0..100. Возвращает ``None`` для пустого списка.
    """
    if not values:
        return None
    if not 0 <= p <= 100:
        raise ValueError("p должен быть в диапазоне [0, 100]")
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (p / 100.0) * (len(ordered) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return float(ordered[low])
    fraction = rank - low
    return float(ordered[low] + (ordered[high] - ordered[low]) * fraction)


def to_naive_utc(dt: datetime) -> datetime:
    """Приводит дату к наивному UTC, чтобы безопасно вычитать разные источники."""
    if dt.tzinfo is not None:
        return dt.astimezone(UTC).replace(tzinfo=None)
    return dt


def diff_days(start: datetime, end: datetime) -> float:
    """Разница между датами в днях (может быть дробной)."""
    delta = to_naive_utc(end) - to_naive_utc(start)
    return delta.total_seconds() / SECONDS_PER_DAY


def first_transition_to(item: WorkItem, status: CanonicalStatus) -> datetime | None:
    """Время первого перехода задачи в указанную каноническую стадию."""
    times = [tr.transitioned_at for tr in item.transitions if tr.to_canonical == status]
    return min(times) if times else None


def created_at(item: WorkItem) -> datetime | None:
    """Момент создания: поле ``created_at`` или время самого раннего перехода."""
    if item.created_at is not None:
        return item.created_at
    times = [tr.transitioned_at for tr in item.transitions]
    return min(times) if times else None


def started_at(item: WorkItem) -> datetime | None:
    """Момент начала работы — первый переход в IN_PROGRESS."""
    return first_transition_to(item, CanonicalStatus.IN_PROGRESS)


def done_at(item: WorkItem) -> datetime | None:
    """Момент завершения: первый переход в DONE, иначе ``closed_at``."""
    done = first_transition_to(item, CanonicalStatus.DONE)
    if done is not None:
        return done
    if item.canonical_status == CanonicalStatus.DONE:
        return item.closed_at
    return None


def is_done(item: WorkItem) -> bool:
    return item.canonical_status == CanonicalStatus.DONE
