"""Модель рабочего элемента (задачи)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import CanonicalStatus, SourceType, WorkItemType, enum_column

if TYPE_CHECKING:
    from app.models.member import Member
    from app.models.project import Project
    from app.models.sprint import Sprint
    from app.models.status_transition import StatusTransition
    from app.models.team import Team


class WorkItem(Base, TimestampMixin):
    __tablename__ = "work_items"
    __table_args__ = (
        # В рамках одного источника внешний идентификатор уникален.
        UniqueConstraint("source", "external_id", name="uq_work_item_source_external"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    team_id: Mapped[int | None] = mapped_column(
        ForeignKey("teams.id", ondelete="SET NULL"), index=True, nullable=True
    )
    sprint_id: Mapped[int | None] = mapped_column(
        ForeignKey("sprints.id", ondelete="SET NULL"), index=True, nullable=True
    )
    assignee_id: Mapped[int | None] = mapped_column(
        ForeignKey("members.id", ondelete="SET NULL"), index=True, nullable=True
    )

    source: Mapped[SourceType] = mapped_column(enum_column(SourceType))
    # Идентификатор и человекочитаемый ключ во внешней системе (например, #42 / PROJ-42).
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    external_key: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)

    title: Mapped[str] = mapped_column(String(1024))
    type: Mapped[WorkItemType] = mapped_column(enum_column(WorkItemType), default=WorkItemType.TASK)

    # Сырой статус из источника и нормализованная каноническая стадия.
    raw_status: Mapped[str] = mapped_column(String(255))
    canonical_status: Mapped[CanonicalStatus] = mapped_column(
        enum_column(CanonicalStatus), index=True
    )

    story_points: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Метки времени из источника.
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped[Project] = relationship(back_populates="work_items")
    team: Mapped[Team | None] = relationship(back_populates="work_items")
    sprint: Mapped[Sprint | None] = relationship(back_populates="work_items")
    assignee: Mapped[Member | None] = relationship(back_populates="assigned_items")
    transitions: Mapped[list[StatusTransition]] = relationship(
        back_populates="work_item",
        cascade="all, delete-orphan",
        order_by="StatusTransition.transitioned_at",
    )
