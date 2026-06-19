"""Модель корпуса оценок для AI-оценки проектов (RAG).

``EstimateExample`` — прошлая смета компании: исходное требование/ТЗ, содержимое
сметы и векторное представление (embedding) для семантического поиска похожих
оценок. Поиск выполняется в Postgres через расширение pgvector; в тестовом SQLite
колонка деградирует до JSON (там поиск не используется).
"""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin

#: Размерность эмбеддинга (BGE-M3, dense). Меняется только вместе с миграцией.
EMBED_DIM = 1024


class EstimateExample(Base, TimestampMixin):
    """Пример оценки из корпуса компании — единица базы знаний RAG."""

    __tablename__ = "estimate_examples"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(512))
    # Исходное требование/ТЗ, по которому делалась оценка.
    requirement_text: Mapped[str] = mapped_column(Text)
    # Содержимое сметы (markdown/текст): разбивка по задачам, роли, часы.
    content: Mapped[str] = mapped_column(Text)
    # Метаданные: тип проекта, стек, итоговые часы/стоимость и т.п.
    meta: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict)
    # Вектор для поиска похожих (pgvector на Postgres; JSON на SQLite).
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(EMBED_DIM).with_variant(sa.JSON(), "sqlite"),
        nullable=True,
    )


class EstimateTemplate(Base, TimestampMixin):
    """MD-шаблон сметы с плейсхолдерами ``{{...}}`` для рендера результата."""

    __tablename__ = "estimate_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    description: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    body: Mapped[str] = mapped_column(Text)
    is_default: Mapped[bool] = mapped_column(default=False)


class Estimate(Base, TimestampMixin):
    """Сохранённый результат AI-оценки: смета (markdown) + структура и итоги."""

    __tablename__ = "estimates"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"), index=True, nullable=True
    )
    template_id: Mapped[int | None] = mapped_column(
        ForeignKey("estimate_templates.id", ondelete="SET NULL"), nullable=True
    )
    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(512))
    requirement_text: Mapped[str] = mapped_column(Text)
    result_markdown: Mapped[str] = mapped_column(Text)
    line_items: Mapped[list[Any]] = mapped_column(sa.JSON, default=list)
    totals: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict)
    used_example_ids: Mapped[list[Any]] = mapped_column(sa.JSON, default=list)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
