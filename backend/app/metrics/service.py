"""Сервис метрик: загрузка данных проекта из БД и делегирование движку.

Все запрашивающие функции принимают общие фильтры (команда, спринт, период)
через именованные аргументы. Период фильтрует задачи по дате создания
(``WorkItem.created_at``).
"""

from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import Select, select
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


def _apply_item_filters(
    stmt: Select[tuple[WorkItem]],
    *,
    team_id: int | None,
    sprint_id: int | None,
    date_from: date | None,
    date_to: date | None,
) -> Select[tuple[WorkItem]]:
    if team_id is not None:
        stmt = stmt.where(WorkItem.team_id == team_id)
    if sprint_id is not None:
        stmt = stmt.where(WorkItem.sprint_id == sprint_id)
    if date_from is not None:
        stmt = stmt.where(WorkItem.created_at >= datetime.combine(date_from, time.min))
    if date_to is not None:
        stmt = stmt.where(WorkItem.created_at <= datetime.combine(date_to, time.max))
    return stmt


def _load_items(
    db: Session,
    project_id: int,
    *,
    team_id: int | None = None,
    sprint_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[WorkItem]:
    stmt = (
        select(WorkItem)
        .where(WorkItem.project_id == project_id)
        .options(selectinload(WorkItem.transitions))
    )
    stmt = _apply_item_filters(
        stmt,
        team_id=team_id,
        sprint_id=sprint_id,
        date_from=date_from,
        date_to=date_to,
    )
    return list(db.scalars(stmt).all())


def _load_sprints(db: Session, project_id: int, *, sprint_id: int | None = None) -> list[Sprint]:
    stmt = select(Sprint).where(Sprint.project_id == project_id).order_by(Sprint.id)
    if sprint_id is not None:
        stmt = stmt.where(Sprint.id == sprint_id)
    return list(db.scalars(stmt).all())


def _load_members(db: Session, project_id: int, *, team_id: int | None = None) -> list[Member]:
    stmt = select(Member).join(Team, Member.team_id == Team.id).where(Team.project_id == project_id)
    if team_id is not None:
        stmt = stmt.where(Member.team_id == team_id)
    return list(db.scalars(stmt).all())


def lead_time(
    db: Session,
    project_id: int,
    *,
    team_id: int | None = None,
    sprint_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> LeadTimeResult:
    items = _load_items(
        db, project_id, team_id=team_id, sprint_id=sprint_id, date_from=date_from, date_to=date_to
    )
    return compute_lead_time(items)


def cycle_time(
    db: Session,
    project_id: int,
    *,
    team_id: int | None = None,
    sprint_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> CycleTimeResult:
    items = _load_items(
        db, project_id, team_id=team_id, sprint_id=sprint_id, date_from=date_from, date_to=date_to
    )
    return compute_cycle_time(items)


def velocity(
    db: Session,
    project_id: int,
    *,
    team_id: int | None = None,
    sprint_id: int | None = None,
) -> list[SprintVelocity]:
    items = _load_items(db, project_id, team_id=team_id, sprint_id=sprint_id)
    sprints = _load_sprints(db, project_id, sprint_id=sprint_id)
    return compute_velocity(items, sprints)


def burndown(db: Session, sprint_id: int, *, use_points: bool = True) -> list[BurndownPoint]:
    sprint = db.get(Sprint, sprint_id)
    if sprint is None:
        return []
    items = _load_items(db, sprint.project_id, sprint_id=sprint_id)
    return compute_burndown(sprint, items, use_points=use_points)


def planned_vs_actual(
    db: Session,
    project_id: int,
    *,
    team_id: int | None = None,
    sprint_id: int | None = None,
) -> list[PlannedVsActual]:
    items = _load_items(db, project_id, team_id=team_id, sprint_id=sprint_id)
    sprints = _load_sprints(db, project_id, sprint_id=sprint_id)
    return compute_planned_vs_actual(items, sprints)


def defect_rate(
    db: Session,
    project_id: int,
    *,
    team_id: int | None = None,
    sprint_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> DefectRate:
    items = _load_items(
        db, project_id, team_id=team_id, sprint_id=sprint_id, date_from=date_from, date_to=date_to
    )
    return compute_defect_rate(items)


def sla(
    db: Session,
    project_id: int,
    config: SlaConfig,
    *,
    team_id: int | None = None,
    sprint_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> SlaResult:
    items = _load_items(
        db, project_id, team_id=team_id, sprint_id=sprint_id, date_from=date_from, date_to=date_to
    )
    return compute_sla(items, config)


def team_load(
    db: Session,
    project_id: int,
    *,
    team_id: int | None = None,
    capacity_by_member: dict[int, float] | None = None,
) -> list[MemberLoad]:
    items = _load_items(db, project_id, team_id=team_id)
    members = _load_members(db, project_id, team_id=team_id)
    return compute_team_load(items, members, capacity_by_member=capacity_by_member)
