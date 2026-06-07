"""Модель проекта — верхнеуровневый контейнер данных."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import SourceType, enum_column

if TYPE_CHECKING:
    from app.models.sprint import Sprint
    from app.models.team import Team
    from app.models.work_item import WorkItem


class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    source: Mapped[SourceType] = mapped_column(enum_column(SourceType), default=SourceType.MANUAL)

    teams: Mapped[list[Team]] = relationship(back_populates="project", cascade="all, delete-orphan")
    sprints: Mapped[list[Sprint]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    work_items: Mapped[list[WorkItem]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
