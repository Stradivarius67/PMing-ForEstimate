"""SLA compliance: доля задач, уложившихся в целевое время (настраиваемые пороги)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.metrics.base import created_at, diff_days, is_done
from app.metrics.lead_time import lead_time_days
from app.models import WorkItem
from app.models.enums import WorkItemType


@dataclass
class SlaConfig:
    """Параметры SLA.

    ``default_target_days`` — порог по умолчанию. ``by_type`` переопределяет
    порог для конкретных типов задач. ``include_open`` включает в расчёт
    незавершённые задачи (просроченные считаются нарушением), используя ``now``.
    """

    default_target_days: float
    by_type: dict[WorkItemType, float] = field(default_factory=dict)
    include_open: bool = False
    now: datetime | None = None

    def threshold_for(self, item_type: WorkItemType) -> float:
        return self.by_type.get(item_type, self.default_target_days)


@dataclass
class SlaBreach:
    """Запись о нарушении SLA."""

    external_key: str | None
    duration_days: float
    threshold_days: float


@dataclass
class SlaResult:
    """Итог по SLA."""

    total: int
    within: int
    breached: int
    breaches: list[SlaBreach] = field(default_factory=list)

    @property
    def compliance_rate(self) -> float | None:
        """Доля задач в рамках SLA (0..1) или ``None`` при пустом наборе."""
        if self.total == 0:
            return None
        return self.within / self.total


def compute_sla(items: Iterable[WorkItem], config: SlaConfig) -> SlaResult:
    """Считает соответствие SLA по задачам.

    Для завершённых задач берётся lead time (создание → выполнение). Для
    незавершённых (если ``include_open``) — возраст задачи на момент ``now``.
    """
    now = config.now or datetime.now(UTC)
    total = 0
    within = 0
    breaches: list[SlaBreach] = []

    for item in items:
        threshold = config.threshold_for(item.type)

        if is_done(item):
            duration = lead_time_days(item)
            if duration is None:
                continue
        elif config.include_open:
            start = created_at(item)
            if start is None:
                continue
            duration = diff_days(start, now)
        else:
            continue

        total += 1
        if duration <= threshold:
            within += 1
        else:
            breaches.append(
                SlaBreach(
                    external_key=item.external_key,
                    duration_days=duration,
                    threshold_days=threshold,
                )
            )

    return SlaResult(
        total=total,
        within=within,
        breached=len(breaches),
        breaches=breaches,
    )
