"""Pydantic-схемы запросов/ответов API."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, Field

from app.metrics.base import DurationStats
from app.metrics.burndown import BurndownPoint
from app.metrics.defect_rate import DefectRate
from app.metrics.planned_vs_actual import PlannedVsActual
from app.metrics.sla import SlaBreach, SlaResult
from app.metrics.team_load import MemberLoad
from app.metrics.velocity import SprintVelocity


class DurationStatsOut(BaseModel):
    """Сводка длительностей (lead/cycle time) в днях."""

    count: int
    mean: float | None = None
    p50: float | None = None
    p85: float | None = None
    p95: float | None = None

    @classmethod
    def from_stats(cls, stats: DurationStats) -> DurationStatsOut:
        return cls(count=stats.count, mean=stats.mean, p50=stats.p50, p85=stats.p85, p95=stats.p95)


class SprintVelocityOut(BaseModel):
    sprint_id: int | None
    sprint_name: str
    completed_points: float
    completed_count: int

    @classmethod
    def from_obj(cls, v: SprintVelocity) -> SprintVelocityOut:
        return cls(
            sprint_id=v.sprint_id,
            sprint_name=v.sprint_name,
            completed_points=v.completed_points,
            completed_count=v.completed_count,
        )


class BurndownPointOut(BaseModel):
    day: date
    remaining: float
    completed: float
    ideal: float

    @classmethod
    def from_obj(cls, p: BurndownPoint) -> BurndownPointOut:
        return cls(day=p.day, remaining=p.remaining, completed=p.completed, ideal=p.ideal)


class PlannedVsActualOut(BaseModel):
    sprint_id: int | None
    sprint_name: str
    planned_points: float
    completed_points: float
    planned_count: int
    completed_count: int
    completion_rate: float | None

    @classmethod
    def from_obj(cls, p: PlannedVsActual) -> PlannedVsActualOut:
        return cls(
            sprint_id=p.sprint_id,
            sprint_name=p.sprint_name,
            planned_points=p.planned_points,
            completed_points=p.completed_points,
            planned_count=p.planned_count,
            completed_count=p.completed_count,
            completion_rate=p.completion_rate,
        )


class DefectRateOut(BaseModel):
    total: int
    defects: int
    rate: float | None

    @classmethod
    def from_obj(cls, d: DefectRate) -> DefectRateOut:
        return cls(total=d.total, defects=d.defects, rate=d.rate)


class SlaBreachOut(BaseModel):
    external_key: str | None
    duration_days: float
    threshold_days: float

    @classmethod
    def from_obj(cls, b: SlaBreach) -> SlaBreachOut:
        return cls(
            external_key=b.external_key,
            duration_days=b.duration_days,
            threshold_days=b.threshold_days,
        )


class SlaResultOut(BaseModel):
    total: int
    within: int
    breached: int
    compliance_rate: float | None
    breaches: list[SlaBreachOut]

    @classmethod
    def from_obj(cls, r: SlaResult) -> SlaResultOut:
        return cls(
            total=r.total,
            within=r.within,
            breached=r.breached,
            compliance_rate=r.compliance_rate,
            breaches=[SlaBreachOut.from_obj(b) for b in r.breaches],
        )


class MemberLoadOut(BaseModel):
    member_id: int | None
    name: str
    wip: int
    assigned_count: int
    capacity: float
    utilization: float | None

    @classmethod
    def from_obj(cls, m: MemberLoad) -> MemberLoadOut:
        return cls(
            member_id=m.member_id,
            name=m.name,
            wip=m.wip,
            assigned_count=m.assigned_count,
            capacity=m.capacity,
            utilization=m.utilization,
        )


# --------------------------------------------------------------------------- #
# Dashboards CRUD
# --------------------------------------------------------------------------- #


class DashboardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    project_id: int | None = None
    config: dict[str, Any] = Field(default_factory=dict)


class DashboardUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    config: dict[str, Any] | None = None


class DashboardOut(BaseModel):
    id: int
    project_id: int | None
    name: str
    config: dict[str, Any]

    model_config = {"from_attributes": True}
