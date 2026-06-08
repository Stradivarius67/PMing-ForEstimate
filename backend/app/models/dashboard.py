"""Модель конфигурации дашборда (хранит произвольный JSON-конфиг)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Dashboard(Base, TimestampMixin):
    __tablename__ = "dashboards"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Дашборд может быть привязан к проекту или быть глобальным (NULL).
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(255))
    # Произвольная конфигурация виджетов/фильтров дашборда.
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
