"""MD-шаблон сметы по умолчанию и рендер результата в markdown."""

from __future__ import annotations

from app.estimation.schemas import LineItem, Totals

DEFAULT_TEMPLATE_NAME = "Стандартная смета"
DEFAULT_TEMPLATE_BODY = """# Оценка: {{title}}

{{summary}}

## Состав работ

{{breakdown_table}}

## Итоги

- Трудозатраты (реалистично): **{{likely_hours}} ч**
- Диапазон часов: {{optimistic_hours}}–{{pessimistic_hours}} ч
- Стоимость (реалистично): **{{total_cost}} {{currency}}**
- Диапазон стоимости: {{optimistic_cost}}–{{pessimistic_cost}} {{currency}}

## Допущения

{{assumptions}}

## Риски

{{risks}}
"""


def _table(line_items: list[LineItem]) -> str:
    if not line_items:
        return "_нет позиций_"
    rows = ["| Задача | Роль | Часы |", "| --- | --- | --- |"]
    for item in line_items:
        rows.append(f"| {item.task} | {item.role} | {item.hours:g} |")
    return "\n".join(rows)


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {x}" for x in items) if items else "—"


def render_estimate(
    body: str,
    *,
    title: str,
    summary: str,
    line_items: list[LineItem],
    totals: Totals,
    assumptions: list[str],
    risks: list[str],
) -> str:
    """Подставляет данные сметы в плейсхолдеры ``{{...}}`` шаблона."""
    context: dict[str, object] = {
        "title": title,
        "summary": summary or "",
        "breakdown_table": _table(line_items),
        "assumptions": _bullets(assumptions),
        "risks": _bullets(risks),
        "currency": totals.currency,
        "total_hours": totals.total_hours,
        "total_cost": totals.total_cost,
        "likely_hours": totals.likely_hours,
        "optimistic_hours": totals.optimistic_hours,
        "pessimistic_hours": totals.pessimistic_hours,
        "optimistic_cost": totals.optimistic_cost,
        "pessimistic_cost": totals.pessimistic_cost,
    }
    out = body
    for key, value in context.items():
        out = out.replace("{{" + key + "}}", str(value))
    return out
