"""Движок расчёта продуктовых/проектных метрик.

Функции движка — чистые: принимают доменные объекты (``WorkItem`` и связанные)
и возвращают результаты-дата-классы. Это упрощает юнит-тесты на эталонных
датасетах. Слой :mod:`app.metrics.service` подгружает данные из БД и делегирует
вычисления этим функциям.
"""

from app.metrics.burndown import BurndownPoint, compute_burndown
from app.metrics.cycle_time import CycleTimeResult, compute_cycle_time, cycle_time_days
from app.metrics.defect_rate import DefectRate, compute_defect_rate
from app.metrics.lead_time import LeadTimeResult, compute_lead_time, lead_time_days
from app.metrics.planned_vs_actual import PlannedVsActual, compute_planned_vs_actual
from app.metrics.sla import SlaConfig, SlaResult, compute_sla
from app.metrics.team_load import MemberLoad, compute_team_load
from app.metrics.velocity import SprintVelocity, compute_velocity

__all__ = [
    "BurndownPoint",
    "compute_burndown",
    "CycleTimeResult",
    "compute_cycle_time",
    "cycle_time_days",
    "DefectRate",
    "compute_defect_rate",
    "LeadTimeResult",
    "compute_lead_time",
    "lead_time_days",
    "PlannedVsActual",
    "compute_planned_vs_actual",
    "SlaConfig",
    "SlaResult",
    "compute_sla",
    "MemberLoad",
    "compute_team_load",
    "SprintVelocity",
    "compute_velocity",
]
