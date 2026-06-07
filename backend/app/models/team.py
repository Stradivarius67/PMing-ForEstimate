"""Модель команды."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.member import Member
    from app.models.project import Project
    from app.models.work_item import WorkItem


class Team(Base, TimestampMixin):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))

    project: Mapped[Project] = relationship(back_populates="teams")
    members: Mapped[list[Member]] = relationship(
        back_populates="team", cascade="all, delete-orphan"
    )
    work_items: Mapped[list[WorkItem]] = relationship(back_populates="team")
