"""Pydantic-схемы запросов/ответов API."""

from __future__ import annotations

import enum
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
# Dashboard config (набор виджетов и их параметры)
# --------------------------------------------------------------------------- #


class WidgetType(str, enum.Enum):
    """Доступные типы виджетов дашборда."""

    LEAD_TIME = "lead_time"
    CYCLE_TIME = "cycle_time"
    VELOCITY = "velocity"
    PLANNED_VS_ACTUAL = "planned_vs_actual"
    BURNDOWN = "burndown"
    SLA = "sla"
    DEFECT_RATE = "defect_rate"
    TEAM_LOAD = "team_load"


class WidgetSpec(BaseModel):
    """Описание одного виджета в конфигурации дашборда."""

    id: str = Field(min_length=1, description="Клиентский уникальный id виджета")
    type: WidgetType
    title: str | None = Field(default=None, max_length=255)
    # Параметры конкретного виджета (например, SLA: target_days/include_open).
    params: dict[str, Any] = Field(default_factory=dict)


class DashboardConfig(BaseModel):
    """Конфигурация дашборда — упорядоченный набор виджетов."""

    widgets: list[WidgetSpec] = Field(default_factory=list)


class WidgetParamSpec(BaseModel):
    """Описание настраиваемого параметра виджета (для UI-конструктора)."""

    name: str
    type: str  # "number" | "boolean"
    label: str
    default: Any = None


class WidgetCatalogItem(BaseModel):
    """Элемент каталога виджетов: тип, подпись, ширина, настраиваемые параметры."""

    type: WidgetType
    label: str
    default_span: int = 1
    params: list[WidgetParamSpec] = Field(default_factory=list)


#: Каталог виджетов — источник правды для UI-конструктора.
WIDGET_CATALOG: list[WidgetCatalogItem] = [
    WidgetCatalogItem(type=WidgetType.LEAD_TIME, label="Lead time", default_span=1),
    WidgetCatalogItem(type=WidgetType.CYCLE_TIME, label="Cycle time", default_span=1),
    WidgetCatalogItem(type=WidgetType.VELOCITY, label="Velocity", default_span=2),
    WidgetCatalogItem(type=WidgetType.PLANNED_VS_ACTUAL, label="Planned vs Actual", default_span=2),
    WidgetCatalogItem(
        type=WidgetType.BURNDOWN,
        label="Burndown",
        default_span=2,
        params=[
            WidgetParamSpec(name="sprint_id", type="number", label="Sprint ID", default=None),
            WidgetParamSpec(
                name="use_points", type="boolean", label="По story points", default=True
            ),
        ],
    ),
    WidgetCatalogItem(
        type=WidgetType.SLA,
        label="SLA compliance",
        default_span=1,
        params=[
            WidgetParamSpec(name="target_days", type="number", label="Порог, дн.", default=5),
            WidgetParamSpec(
                name="include_open", type="boolean", label="С учётом открытых", default=False
            ),
        ],
    ),
    WidgetCatalogItem(type=WidgetType.DEFECT_RATE, label="Defect rate", default_span=1),
    WidgetCatalogItem(type=WidgetType.TEAM_LOAD, label="Загрузка команды", default_span=2),
]


# --------------------------------------------------------------------------- #
# Dashboards CRUD
# --------------------------------------------------------------------------- #


class DashboardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    project_id: int | None = None
    config: DashboardConfig = Field(default_factory=DashboardConfig)


class DashboardUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    config: DashboardConfig | None = None


class DashboardOut(BaseModel):
    id: int
    project_id: int | None
    name: str
    config: DashboardConfig

    model_config = {"from_attributes": True}


# --------------------------------------------------------------------------- #
# Auth & projects
# --------------------------------------------------------------------------- #


class UserCreate(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


class LoginRequest(BaseModel):
    email: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str | None
    is_active: bool

    model_config = {"from_attributes": True}


class ProjectOut(BaseModel):
    id: int
    key: str
    name: str
    role: str | None = None  # роль текущего пользователя в проекте

    model_config = {"from_attributes": True}


class ImportReport(BaseModel):
    """Итог импорта CSV в проект."""

    created: int
    updated: int
    total: int
    row_errors: list[str] = Field(default_factory=list)
