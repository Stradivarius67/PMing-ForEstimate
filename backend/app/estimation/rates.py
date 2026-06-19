"""Детерминированный расчёт итогов сметы: часы × ставка + диапазон.

Числа считаются здесь, в коде, а НЕ моделью — арифметике LLM не доверяем.
"""

from __future__ import annotations

from app.estimation.schemas import LineItem, RoleTotal, Totals

DEFAULT_CURRENCY = "RUB"
DEFAULT_BUFFER = 0.25  # доля сверху для пессимистичной оценки

#: Часовые ставки по ролям по умолчанию. Переопределяются в запросе.
DEFAULT_RATES: dict[str, float] = {
    "analyst": 3000.0,
    "backend": 3000.0,
    "frontend": 3000.0,
    "design": 2800.0,
    "devops": 3500.0,
    "pm": 3500.0,
    "qa": 2500.0,
    "default": 3000.0,
}


def _rate_for(role: str, rates: dict[str, float]) -> float:
    return rates.get(role, rates.get("default", 0.0))


def compute_totals(
    line_items: list[LineItem],
    rates: dict[str, float] | None = None,
    currency: str = DEFAULT_CURRENCY,
    buffer: float = DEFAULT_BUFFER,
) -> Totals:
    """Сводит позиции в итоги: часы и стоимость по ролям + диапазон оценки."""
    merged = {**DEFAULT_RATES, **{k.lower().strip(): v for k, v in (rates or {}).items()}}

    hours_by_role: dict[str, float] = {}
    for item in line_items:
        role = item.role.lower().strip() or "default"
        hours_by_role[role] = hours_by_role.get(role, 0.0) + item.hours

    by_role: list[RoleTotal] = []
    for role in sorted(hours_by_role):
        hours = hours_by_role[role]
        rate = _rate_for(role, merged)
        by_role.append(RoleTotal(role=role, hours=round(hours, 1), rate=rate, cost=hours * rate))

    total_hours = sum(r.hours for r in by_role)
    total_cost = sum(r.cost for r in by_role)

    return Totals(
        currency=currency,
        total_hours=round(total_hours, 1),
        total_cost=round(total_cost, 2),
        by_role=by_role,
        optimistic_hours=round(total_hours * (1 - buffer / 2), 1),
        likely_hours=round(total_hours, 1),
        pessimistic_hours=round(total_hours * (1 + buffer), 1),
        optimistic_cost=round(total_cost * (1 - buffer / 2), 2),
        likely_cost=round(total_cost, 2),
        pessimistic_cost=round(total_cost * (1 + buffer), 2),
    )
