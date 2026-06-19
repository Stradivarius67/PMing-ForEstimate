"""Pydantic-схемы AI-оценки проектов."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class LineItem(BaseModel):
    """Одна позиция сметы: задача, роль, трудозатраты."""

    task: str
    role: str
    hours: float = Field(ge=0)
    notes: str | None = None
    confidence: str | None = None


class RoleTotal(BaseModel):
    """Свод по роли: суммарные часы, ставка, стоимость."""

    role: str
    hours: float
    rate: float
    cost: float


class Totals(BaseModel):
    """Итоги сметы: часы и стоимость (реалистично) + диапазон."""

    currency: str
    total_hours: float
    total_cost: float
    by_role: list[RoleTotal]
    optimistic_hours: float
    likely_hours: float
    pessimistic_hours: float
    optimistic_cost: float
    likely_cost: float
    pessimistic_cost: float


class EstimateRequest(BaseModel):
    """Запрос на оценку: текст ТЗ + параметры подбора и расчёта."""

    requirement_text: str = Field(min_length=1)
    title: str | None = Field(default=None, max_length=512)
    template_id: int | None = None
    project_id: int | None = None
    top_k: int = Field(default=5, ge=0, le=20)
    rates: dict[str, float] | None = None
    currency: str | None = None
    buffer: float | None = Field(default=None, ge=0, le=2)


class UsedExample(BaseModel):
    """Пример из корпуса, использованный при оценке."""

    id: int
    title: str
    distance: float | None = None


class EstimateResponse(BaseModel):
    """Результат оценки: готовая смета (markdown) + структура и итоги."""

    estimate_id: int | None = None
    markdown: str
    summary: str
    line_items: list[LineItem]
    totals: Totals
    assumptions: list[str]
    risks: list[str]
    used_examples: list[UsedExample]


class ExampleIn(BaseModel):
    """Новый пример в корпус оценок."""

    title: str = Field(min_length=1, max_length=512)
    requirement_text: str = Field(min_length=1)
    content: str = Field(min_length=1)
    meta: dict[str, Any] | None = None


class ExampleOut(BaseModel):
    id: int
    title: str

    model_config = {"from_attributes": True}


class TemplateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1024)
    body: str = Field(min_length=1)
    is_default: bool = False


class TemplateOut(BaseModel):
    id: int
    name: str
    description: str | None
    body: str
    is_default: bool

    model_config = {"from_attributes": True}
