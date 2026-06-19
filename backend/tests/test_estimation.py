"""Тесты пайплайна AI-оценки — на фейковой LLM, без Ollama/pgvector."""

from __future__ import annotations

import json
from typing import Any

import pytest
from sqlalchemy import func, select

from app.estimation import agent, rates, service, templates
from app.estimation.schemas import EstimateRequest, LineItem
from app.llm.client import LLMError
from app.models.estimate import Estimate


class FakeLLM:
    """Подменяет LLMClient: chat возвращает заранее заданный JSON-ответ."""

    model_name = "fake-model"

    def __init__(self, content: str) -> None:
        self._content = content

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[0.0, 0.0, 0.0, 0.0] for _ in texts]

    def embed_one(self, text: str) -> list[float]:
        return [0.0, 0.0, 0.0, 0.0]

    def chat(self, messages: list[dict[str, Any]], **kwargs: Any) -> dict[str, Any]:
        return {"role": "assistant", "content": self._content}


def test_compute_totals_sums_hours_cost_and_range() -> None:
    items = [
        LineItem(task="a", role="backend", hours=10),
        LineItem(task="b", role="backend", hours=5),
        LineItem(task="c", role="qa", hours=4),
    ]
    totals = rates.compute_totals(items, currency="RUB", buffer=0.2)

    assert totals.total_hours == 19
    # backend 15*3000 + qa 4*2500 = 45000 + 10000 = 55000
    assert totals.total_cost == 55000
    assert totals.pessimistic_hours == 22.8
    by_role = {r.role: r for r in totals.by_role}
    assert by_role["backend"].hours == 15
    assert by_role["qa"].cost == 10000


def test_render_estimate_fills_all_placeholders() -> None:
    items = [LineItem(task="API", role="backend", hours=10)]
    totals = rates.compute_totals(items)
    markdown = templates.render_estimate(
        templates.DEFAULT_TEMPLATE_BODY,
        title="Проект X",
        summary="Краткое описание",
        line_items=items,
        totals=totals,
        assumptions=["Дизайн готов"],
        risks=["Сжатые сроки"],
    )
    assert "Проект X" in markdown
    assert "backend" in markdown
    assert "{{" not in markdown  # все плейсхолдеры заменены


def test_parse_response_extracts_items_from_noisy_text() -> None:
    raw = (
        'Вот смета: {"line_items":[{"task":"t","role":"backend","hours":3}],'
        '"summary":"итог"} — готово.'
    )
    parsed = agent.parse_response(raw)
    assert len(parsed.line_items) == 1
    assert parsed.line_items[0].hours == 3
    assert parsed.summary == "итог"


def test_parse_response_raises_without_valid_items() -> None:
    with pytest.raises(LLMError):
        agent.parse_response("тут нет json")


def test_create_estimate_end_to_end(db) -> None:
    content = json.dumps(
        {
            "line_items": [
                {"task": "API отчётов", "role": "backend", "hours": 16},
                {"task": "Экран отчётов", "role": "frontend", "hours": 8},
            ],
            "assumptions": ["Доступ к данным есть"],
            "risks": ["Интеграция с 1С"],
            "summary": "Небольшой модуль отчётности.",
        }
    )
    request = EstimateRequest(requirement_text="Нужен модуль отчётов", title="Отчёты")

    response = service.create_estimate(
        db, FakeLLM(content), request, retriever=lambda *a: [], created_by_id=None
    )

    assert response.estimate_id is not None
    assert len(response.line_items) == 2
    assert response.totals.total_hours == 24
    assert response.totals.total_cost == 24 * 3000  # backend+frontend по 3000
    assert "Отчёты" in response.markdown
    assert str(response.totals.total_cost) in response.markdown
    # результат сохранён в БД
    assert db.scalar(select(func.count()).select_from(Estimate)) == 1
