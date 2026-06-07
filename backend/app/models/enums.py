"""Перечисления домена и портативный тип Enum для хранения как VARCHAR + CHECK."""

import enum

from sqlalchemy import Enum as SAEnum


class CanonicalStatus(str, enum.Enum):
    """Канонические стадии жизненного цикла задачи (для метрик потока)."""

    BACKLOG = "backlog"
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"
    CANCELLED = "cancelled"


class WorkItemType(str, enum.Enum):
    """Тип рабочего элемента."""

    EPIC = "epic"
    STORY = "story"
    TASK = "task"
    BUG = "bug"
    SUBTASK = "subtask"
    OTHER = "other"


class SourceType(str, enum.Enum):
    """Источник данных, из которого пришёл элемент."""

    MANUAL = "manual"
    CSV = "csv"
    GITHUB = "github"
    GITLAB = "gitlab"


class SprintState(str, enum.Enum):
    """Состояние спринта."""

    FUTURE = "future"
    ACTIVE = "active"
    CLOSED = "closed"


def enum_column(py_enum: type[enum.Enum]) -> SAEnum:
    """Возвращает портативный SQLAlchemy-Enum (VARCHAR + CHECK).

    `native_enum=False` хранит значение строкой и навешивает CHECK-ограничение —
    одинаково работает в SQLite (тесты) и Postgres (прод), без нативных PG-типов,
    которые усложняют миграции Alembic.
    """
    return SAEnum(
        py_enum,
        native_enum=False,
        length=32,
        values_callable=lambda e: [member.value for member in e],
    )
