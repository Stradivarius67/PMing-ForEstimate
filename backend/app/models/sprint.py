"""Модель спринта."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import SprintState, enum_column

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.work_item import WorkItem


class Sprint(Base, TimestampMixin):
    __tablename__ = "sprints"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    state: Mapped[SprintState] = mapped_column(enum_column(SprintState), default=SprintState.FUTURE)
    start_date: Mapped[date | None] = mapped_column(nullable=True)
    end_date: Mapped[date | None] = mapped_column(nullable=True)

    project: Mapped[Project] = relationship(back_populates="sprints")
    work_items: Mapped[list[WorkItem]] = relationship(back_populates="sprint")
