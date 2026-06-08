"""Интеграционные тесты сервиса метрик (загрузка из БД + расчёт)."""

from __future__ import annotations

from datetime import date, datetime

from app.metrics import service
from app.metrics.sla import SlaConfig
from app.models import Member, Project, Sprint, StatusTransition, Team, WorkItem
from app.models.enums import CanonicalStatus, SourceType, WorkItemType
from sqlalchemy import select
from sqlalchemy.orm import Session


def day(n: int) -> datetime:
    return datetime(2026, 1, n)


def _seed(db: Session) -> Project:
    project = Project(key="PM", name="PM Metrics", source=SourceType.CSV)
    db.add(project)
    db.flush()

    team = Team(project_id=project.id, name="Core")
    db.add(team)
    db.flush()

    member = Member(name="Alice", team_id=team.id)
    db.add(member)
    db.flush()

    sprint = Sprint(
        project_id=project.id,
        name="Sprint 1",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
    )
    db.add(sprint)
    db.flush()

    done = WorkItem(
        project_id=project.id,
        sprint_id=sprint.id,
        assignee_id=member.id,
        source=SourceType.CSV,
        title="Done story",
        raw_status="Done",
        canonical_status=CanonicalStatus.DONE,
        type=WorkItemType.STORY,
        story_points=5,
        created_at=day(1),
        transitions=[
            StatusTransition(
                to_status="in_progress",
                to_canonical=CanonicalStatus.IN_PROGRESS,
                transitioned_at=day(2),
            ),
            StatusTransition(
                to_status="done",
                to_canonical=CanonicalStatus.DONE,
                transitioned_at=day(4),
            ),
        ],
    )
    wip = WorkItem(
        project_id=project.id,
        sprint_id=sprint.id,
        assignee_id=member.id,
        source=SourceType.CSV,
        title="Bug in progress",
        raw_status="In Progress",
        canonical_status=CanonicalStatus.IN_PROGRESS,
        type=WorkItemType.BUG,
        story_points=3,
    )
    db.add_all([done, wip])
    db.flush()
    return project


def test_service_lead_and_cycle_time(db: Session) -> None:
    project = _seed(db)
    lead = service.lead_time(db, project.id)
    cycle = service.cycle_time(db, project.id)

    assert lead.count == 1
    assert lead.p50 == 3.0  # created day1 -> done day4
    assert cycle.count == 1
    assert cycle.p50 == 2.0  # in_progress day2 -> done day4


def test_service_velocity_and_planned_vs_actual(db: Session) -> None:
    project = _seed(db)
    velocity = service.velocity(db, project.id)
    assert velocity[0].completed_points == 5.0
    assert velocity[0].completed_count == 1

    pva = service.planned_vs_actual(db, project.id)[0]
    assert pva.planned_points == 8.0
    assert pva.completed_points == 5.0


def test_service_burndown_and_team_load(db: Session) -> None:
    project = _seed(db)
    sprint = db.scalars(select(Sprint)).first()
    burndown = service.burndown(db, sprint.id)
    assert len(burndown) == 5  # 01-01 .. 01-05
    assert burndown[0].remaining == 8.0  # 5 + 3
    assert burndown[-1].remaining == 3.0  # 5 списано к 01-04

    loads = service.team_load(db, project.id)
    assert loads[0].wip == 1  # одна задача in_progress
    assert loads[0].assigned_count == 1


def test_service_defect_rate_and_sla(db: Session) -> None:
    project = _seed(db)
    defects = service.defect_rate(db, project.id)
    assert defects.total == 2
    assert defects.defects == 1

    sla = service.sla(db, project.id, SlaConfig(default_target_days=2))
    # один done за 3 дня (нарушение порога 2)
    assert sla.total == 1
    assert sla.breached == 1
