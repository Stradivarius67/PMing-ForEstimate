"""Эталонные юнит-тесты движка метрик (чистые функции)."""

from __future__ import annotations

from datetime import date, datetime

import pytest
from app.metrics.base import percentile
from app.metrics.burndown import compute_burndown
from app.metrics.cycle_time import compute_cycle_time
from app.metrics.defect_rate import compute_defect_rate
from app.metrics.lead_time import compute_lead_time
from app.metrics.planned_vs_actual import compute_planned_vs_actual
from app.metrics.sla import SlaConfig, compute_sla
from app.metrics.team_load import compute_team_load
from app.metrics.velocity import compute_velocity
from app.models.enums import CanonicalStatus, WorkItemType

from tests.metrics_helpers import make_item, make_member, make_sprint, tr


def day(n: int) -> datetime:
    return datetime(2026, 1, n)


# --------------------------------------------------------------------------- #
# percentile
# --------------------------------------------------------------------------- #


def test_percentile_linear_interpolation() -> None:
    values = list(range(1, 11))  # 1..10
    assert percentile(values, 50) == pytest.approx(5.5)
    assert percentile(values, 85) == pytest.approx(8.65)
    assert percentile(values, 95) == pytest.approx(9.55)


def test_percentile_edge_cases() -> None:
    assert percentile([], 50) is None
    assert percentile([7], 95) == 7.0
    with pytest.raises(ValueError):
        percentile([1, 2], 150)


# --------------------------------------------------------------------------- #
# lead time
# --------------------------------------------------------------------------- #


def _done_after(created_day: int, done_day: int):
    return make_item(
        status=CanonicalStatus.DONE,
        created_at=day(created_day),
        transitions=[tr(CanonicalStatus.DONE, day(done_day))],
    )


def test_lead_time_percentiles() -> None:
    items = [_done_after(1, 1 + d) for d in (1, 2, 3, 4)]  # durations 1..4
    items.append(make_item(status=CanonicalStatus.TODO, created_at=day(1)))  # игнор
    result = compute_lead_time(items)

    assert result.count == 4
    assert result.mean == pytest.approx(2.5)
    assert result.p50 == pytest.approx(2.5)
    assert result.p85 == pytest.approx(3.55)
    assert result.p95 == pytest.approx(3.85)


def test_lead_time_empty() -> None:
    result = compute_lead_time([])
    assert result.count == 0
    assert result.p50 is None


# --------------------------------------------------------------------------- #
# cycle time
# --------------------------------------------------------------------------- #


def test_cycle_time_from_start_to_done() -> None:
    item_a = make_item(
        status=CanonicalStatus.DONE,
        created_at=day(1),
        transitions=[
            tr(CanonicalStatus.IN_PROGRESS, day(2)),
            tr(CanonicalStatus.DONE, day(5)),
        ],
    )
    item_b = make_item(
        status=CanonicalStatus.DONE,
        created_at=day(1),
        transitions=[
            tr(CanonicalStatus.IN_PROGRESS, day(1)),
            tr(CanonicalStatus.DONE, day(2)),
        ],
    )
    # никогда не начиналась — игнорируется
    item_c = make_item(
        status=CanonicalStatus.DONE,
        created_at=day(1),
        transitions=[tr(CanonicalStatus.DONE, day(3))],
    )
    result = compute_cycle_time([item_a, item_b, item_c])

    assert result.count == 2
    assert sorted(result.values) == [1.0, 3.0]
    assert result.p50 == pytest.approx(2.0)


# --------------------------------------------------------------------------- #
# velocity
# --------------------------------------------------------------------------- #


def test_velocity_per_sprint() -> None:
    s1 = make_sprint(1, "Sprint 1")
    s2 = make_sprint(2, "Sprint 2")
    items = [
        make_item(status=CanonicalStatus.DONE, sprint_id=1, story_points=3),
        make_item(status=CanonicalStatus.DONE, sprint_id=1, story_points=5),
        make_item(status=CanonicalStatus.TODO, sprint_id=1, story_points=8),  # не done
        make_item(status=CanonicalStatus.DONE, sprint_id=2, story_points=2),
    ]
    result = compute_velocity(items, [s1, s2])

    assert result[0].completed_points == pytest.approx(8.0)
    assert result[0].completed_count == 2
    assert result[1].completed_points == pytest.approx(2.0)
    assert result[1].completed_count == 1


# --------------------------------------------------------------------------- #
# burndown
# --------------------------------------------------------------------------- #


def test_burndown_remaining_and_ideal() -> None:
    sprint = make_sprint(1, "S", start_date=date(2026, 1, 1), end_date=date(2026, 1, 4))
    items = [
        make_item(
            status=CanonicalStatus.DONE,
            sprint_id=1,
            story_points=2,
            transitions=[tr(CanonicalStatus.DONE, day(2))],
        ),
        make_item(
            status=CanonicalStatus.DONE,
            sprint_id=1,
            story_points=3,
            transitions=[tr(CanonicalStatus.DONE, day(4))],
        ),
        make_item(status=CanonicalStatus.IN_PROGRESS, sprint_id=1, story_points=5),
    ]
    points = compute_burndown(sprint, items, use_points=True)

    assert len(points) == 4  # 01-01 .. 01-04
    assert points[0].remaining == pytest.approx(10.0)
    assert points[0].ideal == pytest.approx(10.0)
    assert points[1].remaining == pytest.approx(8.0)
    assert points[1].ideal == pytest.approx(10 * (1 - 1 / 3))
    assert points[3].remaining == pytest.approx(5.0)
    assert points[3].ideal == pytest.approx(0.0)


def test_burndown_without_dates_is_empty() -> None:
    sprint = make_sprint(1, "S")
    assert compute_burndown(sprint, []) == []


# --------------------------------------------------------------------------- #
# planned vs actual
# --------------------------------------------------------------------------- #


def test_planned_vs_actual() -> None:
    sprint = make_sprint(1, "S")
    items = [
        make_item(status=CanonicalStatus.DONE, sprint_id=1, story_points=2),
        make_item(status=CanonicalStatus.DONE, sprint_id=1, story_points=3),
        make_item(status=CanonicalStatus.TODO, sprint_id=1, story_points=5),
    ]
    result = compute_planned_vs_actual(items, [sprint])[0]

    assert result.planned_points == pytest.approx(10.0)
    assert result.completed_points == pytest.approx(5.0)
    assert result.planned_count == 3
    assert result.completed_count == 2
    assert result.completion_rate == pytest.approx(0.5)


# --------------------------------------------------------------------------- #
# defect rate
# --------------------------------------------------------------------------- #


def test_defect_rate() -> None:
    items = [
        make_item(item_type=WorkItemType.BUG),
        make_item(item_type=WorkItemType.BUG),
        make_item(item_type=WorkItemType.TASK),
        make_item(item_type=WorkItemType.STORY),
    ]
    result = compute_defect_rate(items)
    assert result.total == 4
    assert result.defects == 2
    assert result.rate == pytest.approx(0.5)


def test_defect_rate_empty() -> None:
    assert compute_defect_rate([]).rate is None


# --------------------------------------------------------------------------- #
# SLA
# --------------------------------------------------------------------------- #


def test_sla_compliance_on_done_items() -> None:
    within = make_item(
        status=CanonicalStatus.DONE,
        created_at=day(1),
        transitions=[tr(CanonicalStatus.DONE, day(3))],  # 2 дня
        external_key="OK-1",
    )
    breach = make_item(
        status=CanonicalStatus.DONE,
        created_at=day(1),
        transitions=[tr(CanonicalStatus.DONE, day(6))],  # 5 дней
        external_key="BAD-1",
    )
    result = compute_sla([within, breach], SlaConfig(default_target_days=3))

    assert result.total == 2
    assert result.within == 1
    assert result.breached == 1
    assert result.compliance_rate == pytest.approx(0.5)
    assert result.breaches[0].external_key == "BAD-1"


def test_sla_threshold_by_type() -> None:
    config = SlaConfig(default_target_days=5, by_type={WorkItemType.BUG: 1})
    assert config.threshold_for(WorkItemType.BUG) == 1
    assert config.threshold_for(WorkItemType.TASK) == 5

    bug = make_item(
        status=CanonicalStatus.DONE,
        item_type=WorkItemType.BUG,
        created_at=day(1),
        transitions=[tr(CanonicalStatus.DONE, day(3))],  # 2 дня > 1
        external_key="BUG-1",
    )
    result = compute_sla([bug], config)
    assert result.breached == 1


def test_sla_include_open_overdue() -> None:
    open_item = make_item(status=CanonicalStatus.IN_PROGRESS, created_at=day(1))
    config = SlaConfig(default_target_days=3, include_open=True, now=day(10))
    result = compute_sla([open_item], config)
    assert result.total == 1
    assert result.breached == 1


def test_sla_excludes_open_by_default() -> None:
    open_item = make_item(status=CanonicalStatus.IN_PROGRESS, created_at=day(1))
    result = compute_sla([open_item], SlaConfig(default_target_days=3))
    assert result.total == 0
    assert result.compliance_rate is None


# --------------------------------------------------------------------------- #
# team load
# --------------------------------------------------------------------------- #


def test_team_load_wip_and_utilization() -> None:
    m1 = make_member(1, "Alice")
    m2 = make_member(2, "Bob")
    items = [
        make_item(status=CanonicalStatus.IN_PROGRESS, assignee_id=1),
        make_item(status=CanonicalStatus.IN_REVIEW, assignee_id=1),
        make_item(status=CanonicalStatus.TODO, assignee_id=1),
        make_item(status=CanonicalStatus.DONE, assignee_id=1),
        make_item(status=CanonicalStatus.BACKLOG, assignee_id=2),
    ]
    loads = {load.member_id: load for load in compute_team_load(items, [m1, m2])}

    assert loads[1].wip == 2
    assert loads[1].assigned_count == 3
    assert loads[1].utilization == pytest.approx(0.4)  # 2 / 5
    assert loads[2].wip == 0
    assert loads[2].assigned_count == 1


def test_team_load_custom_capacity() -> None:
    m1 = make_member(1, "Alice")
    items = [
        make_item(status=CanonicalStatus.IN_PROGRESS, assignee_id=1),
        make_item(status=CanonicalStatus.IN_REVIEW, assignee_id=1),
    ]
    loads = compute_team_load(items, [m1], capacity_by_member={1: 4})
    assert loads[0].utilization == pytest.approx(0.5)  # 2 / 4
