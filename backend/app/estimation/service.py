"""Оркестрация AI-оценки: подбор → агент → расчёт → рендер → сохранение."""

from __future__ import annotations

from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.estimation import agent, rates, retrieval, templates
from app.estimation.schemas import EstimateRequest, EstimateResponse, Totals, UsedExample
from app.llm.client import LLMClient
from app.models.estimate import Estimate, EstimateExample, EstimateTemplate

#: Сигнатура функции подбора похожих примеров (подменяется в тестах).
Retriever = Callable[[Session, LLMClient, str, int], list[tuple[EstimateExample, float]]]


def _resolve_template(db: Session, template_id: int | None) -> tuple[int | None, str]:
    """Возвращает (id, body): по id, иначе дефолтный из БД, иначе встроенный."""
    if template_id is not None:
        template = db.get(EstimateTemplate, template_id)
        if template is not None:
            return template.id, template.body
    default = db.scalar(select(EstimateTemplate).where(EstimateTemplate.is_default.is_(True)))
    if default is not None:
        return default.id, default.body
    return None, templates.DEFAULT_TEMPLATE_BODY


def create_estimate(
    db: Session,
    llm: LLMClient,
    request: EstimateRequest,
    *,
    retriever: Retriever | None = None,
    created_by_id: int | None = None,
) -> EstimateResponse:
    """Полный цикл оценки по ТЗ и возврат готовой сметы (markdown + числа)."""
    retrieve = retriever or retrieval.retrieve_similar
    matched = retrieve(db, llm, request.requirement_text, request.top_k)
    examples = [example for example, _ in matched]

    parsed = agent.generate(llm, request.requirement_text, examples)
    totals: Totals = rates.compute_totals(
        parsed.line_items,
        request.rates,
        request.currency or rates.DEFAULT_CURRENCY,
        request.buffer if request.buffer is not None else rates.DEFAULT_BUFFER,
    )

    template_id, body = _resolve_template(db, request.template_id)
    title = request.title or "Без названия"
    markdown = templates.render_estimate(
        body,
        title=title,
        summary=parsed.summary,
        line_items=parsed.line_items,
        totals=totals,
        assumptions=parsed.assumptions,
        risks=parsed.risks,
    )

    estimate = Estimate(
        project_id=request.project_id,
        template_id=template_id,
        created_by_id=created_by_id,
        title=title,
        requirement_text=request.requirement_text,
        result_markdown=markdown,
        line_items=[item.model_dump() for item in parsed.line_items],
        totals=totals.model_dump(),
        used_example_ids=[example.id for example in examples],
        model=getattr(llm, "model_name", None),
    )
    db.add(estimate)
    db.commit()
    db.refresh(estimate)

    return EstimateResponse(
        estimate_id=estimate.id,
        markdown=markdown,
        summary=parsed.summary,
        line_items=parsed.line_items,
        totals=totals,
        assumptions=parsed.assumptions,
        risks=parsed.risks,
        used_examples=[
            UsedExample(id=example.id, title=example.title, distance=dist)
            for example, dist in matched
        ],
    )
