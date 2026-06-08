"""Загрузка команды: WIP на человека, capacity vs assigned."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.models import Member, WorkItem
from app.models.enums import CanonicalStatus

#: Стадии, считающиеся активной работой в процессе (WIP).
WIP_STATUSES = (CanonicalStatus.IN_PROGRESS, CanonicalStatus.IN_REVIEW)

#: Стадии, считающиеся «назначенной» (ещё не закрытой) работой.
ASSIGNED_STATUSES = (
    CanonicalStatus.BACKLOG,
    CanonicalStatus.TODO,
    CanonicalStatus.IN_PROGRESS,
    CanonicalStatus.IN_REVIEW,
)

DEFAULT_CAPACITY = 5.0


@dataclass
class MemberLoad:
    """Загрузка одного участника команды."""

    member_id: int | None
    name: str
    wip: int
    assigned_count: int
    capacity: float

    @property
    def utilization(self) -> float | None:
        """Отношение WIP к capacity (>1 — перегрузка) или ``None`` при capacity 0."""
        if self.capacity == 0:
            return None
        return self.wip / self.capacity


def compute_team_load(
    items: Iterable[WorkItem],
    members: Iterable[Member],
    *,
    capacity_by_member: dict[int, float] | None = None,
    default_capacity: float = DEFAULT_CAPACITY,
) -> list[MemberLoad]:
    """Считает WIP и загрузку для каждого участника.

    WIP — задачи в стадиях IN_PROGRESS/IN_REVIEW; assigned — все незакрытые
    назначенные задачи. ``capacity_by_member`` задаёт индивидуальную ёмкость.
    """
    items = list(items)
    capacity_by_member = capacity_by_member or {}
    result: list[MemberLoad] = []

    for member in members:
        owned = [i for i in items if i.assignee_id == member.id]
        wip = sum(1 for i in owned if i.canonical_status in WIP_STATUSES)
        assigned = sum(1 for i in owned if i.canonical_status in ASSIGNED_STATUSES)
        capacity = capacity_by_member.get(member.id, default_capacity)
        result.append(
            MemberLoad(
                member_id=member.id,
                name=member.name,
                wip=wip,
                assigned_count=assigned,
                capacity=capacity,
            )
        )
    return result
