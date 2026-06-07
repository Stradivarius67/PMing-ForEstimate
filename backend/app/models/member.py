"""Модель участника команды (исполнителя)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.team import Team
    from app.models.work_item import WorkItem


class Member(Base, TimestampMixin):
    __tablename__ = "members"

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int | None] = mapped_column(
        ForeignKey("teams.id", ondelete="SET NULL"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(320), index=True, nullable=True)
    # Идентификатор/логин во внешней системе (например, GitHub login).
    external_id: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)

    team: Mapped[Team | None] = relationship(back_populates="members")
    assigned_items: Mapped[list[WorkItem]] = relationship(back_populates="assignee")
