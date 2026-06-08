"""Сервис метрик: загрузка данных проекта из БД и делегирование движку."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.metrics.burndown import BurndownPoint, compute_burndown
from app.metrics.cycle_time import CycleTimeResult, compute_cycle_time
from app.metrics.defect_rate import DefectRate, compute_defect_rate
from app.metrics.lead_time import LeadTimeResult, compute_lead_time
from app.metrics.planned_vs_actual import PlannedVsActual, compute_planned_vs_actual
from app.metrics.sla import SlaConfig, SlaResult, compute_sla
from app.metrics.team_load import MemberLoad, compute_team_load
from app.metrics.velocity import SprintVelocity, compute_velocity
from app.models import Member, Sprint, Team, WorkItem


def _load_items(db: Session, project_id: int) -> list[WorkItem]:
    stmt = (
        select(WorkItem)
        .where(WorkItem.project_id == project_id)
        .options(selectinload(WorkItem.transitions))
    )
    return list(db.scalars(stmt).all())


def _load_sprints(db: Session, project_id: int) -> list[Sprint]:
    stmt = select(Sprint).where(Sprint.project_id == project_id).order_by(Sprint.id)
    return list(db.scalars(stmt).all())


def _load_members(db: Session, project_id: int) -> list[Member]:
    stmt = select(Member).join(Team, Member.team_id == Team.id).where(Team.project_id == project_id)
    return list(db.scalars(stmt).all())


def lead_time(db: Session, project_id: int) -> LeadTimeResult:
    return compute_lead_time(_load_items(db, project_id))


def cycle_time(db: Session, project_id: int) -> CycleTimeResult:
    return compute_cycle_time(_load_items(db, project_id))


def velocity(db: Session, project_id: int) -> list[SprintVelocity]:
    return compute_velocity(_load_items(db, project_id), _load_sprints(db, project_id))


def burndown(db: Session, sprint_id: int, *, use_points: bool = True) -> list[BurndownPoint]:
    sprint = db.get(Sprint, sprint_id)
    if sprint is None:
        return []
    items = _load_items(db, sprint.project_id)
    return compute_burndown(sprint, items, use_points=use_points)


def planned_vs_actual(db: Session, project_id: int) -> list[PlannedVsActual]:
    return compute_planned_vs_actual(_load_items(db, project_id), _load_sprints(db, project_id))


def defect_rate(db: Session, project_id: int) -> DefectRate:
    return compute_defect_rate(_load_items(db, project_id))


def sla(db: Session, project_id: int, config: SlaConfig) -> SlaResult:
    return compute_sla(_load_items(db, project_id), config)


def team_load(
    db: Session,
    project_id: int,
    *,
    capacity_by_member: dict[int, float] | None = None,
) -> list[MemberLoad]:
    return compute_team_load(
        _load_items(db, project_id),
        _load_members(db, project_id),
        capacity_by_member=capacity_by_member,
    )
