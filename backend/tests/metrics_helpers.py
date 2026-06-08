"""Фабрики доменных объектов для эталонных тестов движка метрик."""

from __future__ import annotations

from datetime import datetime

from app.models import Member, Sprint, StatusTransition, WorkItem
from app.models.enums import CanonicalStatus, SourceType, WorkItemType


def tr(
    to_canonical: CanonicalStatus,
    at: datetime,
    from_canonical: CanonicalStatus | None = None,
) -> StatusTransition:
    return StatusTransition(
        from_status=from_canonical.value if from_canonical else None,
        to_status=to_canonical.value,
        from_canonical=from_canonical,
        to_canonical=to_canonical,
        transitioned_at=at,
    )


def make_item(
    *,
    status: CanonicalStatus = CanonicalStatus.DONE,
    created_at: datetime | None = None,
    closed_at: datetime | None = None,
    transitions: list[StatusTransition] | None = None,
    sprint_id: int | None = None,
    story_points: float | None = None,
    item_type: WorkItemType = WorkItemType.TASK,
    assignee_id: int | None = None,
    external_key: str | None = None,
) -> WorkItem:
    return WorkItem(
        source=SourceType.CSV,
        title="t",
        raw_status=status.value,
        canonical_status=status,
        created_at=created_at,
        closed_at=closed_at,
        sprint_id=sprint_id,
        story_points=story_points,
        type=item_type,
        assignee_id=assignee_id,
        external_key=external_key,
        transitions=transitions or [],
    )


def make_sprint(sprint_id: int, name: str = "S", **kwargs) -> Sprint:
    sprint = Sprint(name=name, **kwargs)
    sprint.id = sprint_id
    return sprint


def make_member(member_id: int, name: str = "M") -> Member:
    member = Member(name=name)
    member.id = member_id
    return member
