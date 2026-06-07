"""Модель перехода статуса задачи — основа метрик потока (lead/cycle time)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import CanonicalStatus, enum_column

if TYPE_CHECKING:
    from app.models.work_item import WorkItem


class StatusTransition(Base):
    __tablename__ = "status_transitions"
    __table_args__ = (Index("ix_status_transitions_item_time", "work_item_id", "transitioned_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    work_item_id: Mapped[int] = mapped_column(
        ForeignKey("work_items.id", ondelete="CASCADE"), index=True
    )

    from_status: Mapped[str | None] = mapped_column(String(255), nullable=True)
    to_status: Mapped[str] = mapped_column(String(255))
    from_canonical: Mapped[CanonicalStatus | None] = mapped_column(
        enum_column(CanonicalStatus), nullable=True
    )
    to_canonical: Mapped[CanonicalStatus] = mapped_column(enum_column(CanonicalStatus))

    transitioned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    work_item: Mapped[WorkItem] = relationship(back_populates="transitions")
