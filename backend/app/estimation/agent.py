"""Агент-оценщик: по ТЗ и похожим примерам генерирует структурную смету."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from pydantic import ValidationError

from app.estimation.schemas import LineItem
from app.llm.client import LLMClient, LLMError
from app.models.estimate import EstimateExample

ALLOWED_ROLES = ["backend", "frontend", "qa", "analyst", "pm", "devops", "design"]

SYSTEM_PROMPT = (
    "Ты — опытный оценщик IT-проектов. По требованию (ТЗ) составь смету в стиле "
    "компании, опираясь на приведённые примеры прошлых оценок. Разбей работу на "
    "задачи, для каждой укажи роль и трудозатраты в рабочих часах.\n"
    "Роли только из набора: " + ", ".join(ALLOWED_ROLES) + ".\n"
    "Ответ — СТРОГО JSON по схеме, без текста вокруг:\n"
    '{"line_items":[{"task":"...","role":"backend","hours":8,"notes":"..."}],'
    '"assumptions":["..."],"risks":["..."],"summary":"..."}'
)


@dataclass
class ParsedEstimate:
    """Разобранный ответ модели."""

    line_items: list[LineItem]
    summary: str = ""
    assumptions: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)


def build_messages(requirement_text: str, examples: list[EstimateExample]) -> list[dict[str, str]]:
    """Собирает сообщения: системная роль + примеры (few-shot) + новое ТЗ."""
    if examples:
        blocks = [
            f"### Пример: {ex.title}\nТребование:\n{ex.requirement_text}\n\nОценка:\n{ex.content}"
            for ex in examples
        ]
        examples_text = "\n\n".join(blocks)
    else:
        examples_text = "(похожих примеров в корпусе нет)"
    user = (
        f"Похожие прошлые оценки компании:\n\n{examples_text}\n\n"
        f"Новое требование (ТЗ):\n{requirement_text}\n\n"
        "Составь смету в JSON по заданной схеме."
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def _extract_json(text: str) -> dict:
    """Извлекает JSON-объект из ответа (терпимо к тексту вокруг)."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end == -1 or end < start:
            raise LLMError("Модель не вернула JSON со сметой") from None
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError(f"Не удалось разобрать JSON ответа: {exc}") from exc


def parse_response(content: str) -> ParsedEstimate:
    """Парсит JSON-ответ модели в :class:`ParsedEstimate` (валидирует позиции)."""
    data = _extract_json(content)
    line_items: list[LineItem] = []
    for raw in data.get("line_items") or []:
        try:
            line_items.append(LineItem.model_validate(raw))
        except ValidationError:
            continue
    if not line_items:
        raise LLMError("В ответе модели нет корректных позиций сметы")
    return ParsedEstimate(
        line_items=line_items,
        summary=str(data.get("summary", "")),
        assumptions=[str(x) for x in (data.get("assumptions") or [])],
        risks=[str(x) for x in (data.get("risks") or [])],
    )


def generate(
    llm: LLMClient, requirement_text: str, examples: list[EstimateExample]
) -> ParsedEstimate:
    """Запрашивает у модели смету в JSON и разбирает её."""
    messages = build_messages(requirement_text, examples)
    message = llm.chat(messages, options={"temperature": 0.2}, format="json")
    return parse_response(str(message.get("content", "")))
