"""Базовый интерфейс коннекторов и общие DTO (паттерн «Стратегия»)."""

from __future__ import annotations

import abc
from collections.abc import Iterable, Iterator
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import SourceType, WorkItemType


class MemberDTO(BaseModel):
    """Исполнитель в нормализованном виде."""

    name: str
    email: str | None = None
    external_id: str | None = None


class TransitionDTO(BaseModel):
    """Переход статуса задачи (сырой статус источника + момент времени)."""

    to_status: str
    transitioned_at: datetime
    from_status: str | None = None


class WorkItemDTO(BaseModel):
    """Рабочий элемент в нормализованном виде, независимом от источника.

    Канонический статус НЕ хранится здесь — он вычисляется на этапе сохранения
    из ``raw_status`` через :func:`app.services.normalization.normalize_status`.
    """

    external_id: str | None = None
    external_key: str | None = None
    title: str
    type: WorkItemType = WorkItemType.TASK
    raw_status: str
    story_points: float | None = None

    created_at: datetime | None = None
    source_updated_at: datetime | None = None
    closed_at: datetime | None = None

    assignee: MemberDTO | None = None
    sprint_name: str | None = None
    team_name: str | None = None

    transitions: list[TransitionDTO] = Field(default_factory=list)


class Connector(abc.ABC):
    """Интерфейс стратегии загрузки.

    Конкретный коннектор знает, как достать данные из своего источника, и
    отдаёт их единым потоком :class:`WorkItemDTO`. Дальнейшее сохранение и
    нормализацию выполняет :func:`app.services.ingestion.ingest`.
    """

    #: Источник, который реализует коннектор (заполняется в подклассе).
    source: SourceType

    @abc.abstractmethod
    def fetch(self) -> Iterable[WorkItemDTO]:
        """Возвращает поток нормализованных рабочих элементов."""
        raise NotImplementedError


# Реестр: SourceType -> класс коннектора.
CONNECTOR_REGISTRY: dict[SourceType, type[Connector]] = {}


def register_connector(cls: type[Connector]) -> type[Connector]:
    """Декоратор: регистрирует коннектор в :data:`CONNECTOR_REGISTRY`."""
    if not getattr(cls, "source", None):
        raise ValueError(f"{cls.__name__} не задаёт атрибут `source`")
    CONNECTOR_REGISTRY[cls.source] = cls
    return cls


def iter_items(connector: Connector) -> Iterator[WorkItemDTO]:
    """Утилита: гарантированно возвращает итератор по элементам коннектора."""
    yield from connector.fetch()
