"""Нормализация сырых статусов задач в канонические стадии.

Источники (Jira, GitHub, GitLab, CSV-выгрузки) используют разные названия
статусов. Для метрик потока их нужно свести к единому набору
:class:`~app.models.enums.CanonicalStatus`.

Алгоритм:
1. Нормализуем строку (lower, убираем пунктуацию/лишние пробелы).
2. Ищем точное совпадение в словаре синонимов.
3. Если не нашли — эвристика по вхождению ключевых слов.
4. Иначе — fallback на ``TODO`` (неизвестный статус считаем «к выполнению»).
"""

from __future__ import annotations

import re

from app.models.enums import CanonicalStatus

# Точные синонимы: нормализованная строка -> каноническая стадия.
_EXACT: dict[str, CanonicalStatus] = {
    # BACKLOG
    "backlog": CanonicalStatus.BACKLOG,
    "icebox": CanonicalStatus.BACKLOG,
    "triage": CanonicalStatus.BACKLOG,
    "new": CanonicalStatus.BACKLOG,
    # TODO
    "todo": CanonicalStatus.TODO,
    "to do": CanonicalStatus.TODO,
    "open": CanonicalStatus.TODO,
    "ready": CanonicalStatus.TODO,
    "ready for dev": CanonicalStatus.TODO,
    "selected for development": CanonicalStatus.TODO,
    "reopened": CanonicalStatus.TODO,
    # IN_PROGRESS
    "in progress": CanonicalStatus.IN_PROGRESS,
    "in development": CanonicalStatus.IN_PROGRESS,
    "in dev": CanonicalStatus.IN_PROGRESS,
    "doing": CanonicalStatus.IN_PROGRESS,
    "wip": CanonicalStatus.IN_PROGRESS,
    "started": CanonicalStatus.IN_PROGRESS,
    "implementing": CanonicalStatus.IN_PROGRESS,
    # IN_REVIEW
    "in review": CanonicalStatus.IN_REVIEW,
    "review": CanonicalStatus.IN_REVIEW,
    "code review": CanonicalStatus.IN_REVIEW,
    "in code review": CanonicalStatus.IN_REVIEW,
    "qa": CanonicalStatus.IN_REVIEW,
    "in qa": CanonicalStatus.IN_REVIEW,
    "testing": CanonicalStatus.IN_REVIEW,
    "verify": CanonicalStatus.IN_REVIEW,
    # DONE
    "done": CanonicalStatus.DONE,
    "closed": CanonicalStatus.DONE,
    "resolved": CanonicalStatus.DONE,
    "complete": CanonicalStatus.DONE,
    "completed": CanonicalStatus.DONE,
    "merged": CanonicalStatus.DONE,
    "shipped": CanonicalStatus.DONE,
    "deployed": CanonicalStatus.DONE,
    # CANCELLED
    "cancelled": CanonicalStatus.CANCELLED,
    "canceled": CanonicalStatus.CANCELLED,
    "wont do": CanonicalStatus.CANCELLED,
    "wont fix": CanonicalStatus.CANCELLED,
    "rejected": CanonicalStatus.CANCELLED,
    "duplicate": CanonicalStatus.CANCELLED,
    "invalid": CanonicalStatus.CANCELLED,
    "abandoned": CanonicalStatus.CANCELLED,
}

# Эвристика: подстрока -> стадия (проверяется по убыванию приоритета).
# Порядок важен: «in review» должно сработать раньше, чем «in progress»,
# а «not done» раньше общего «done» не нужно — такие случаи редки.
_KEYWORDS: list[tuple[str, CanonicalStatus]] = [
    ("cancel", CanonicalStatus.CANCELLED),
    ("wont", CanonicalStatus.CANCELLED),
    ("reject", CanonicalStatus.CANCELLED),
    ("review", CanonicalStatus.IN_REVIEW),
    ("qa", CanonicalStatus.IN_REVIEW),
    ("test", CanonicalStatus.IN_REVIEW),
    ("progress", CanonicalStatus.IN_PROGRESS),
    ("develop", CanonicalStatus.IN_PROGRESS),
    ("doing", CanonicalStatus.IN_PROGRESS),
    ("backlog", CanonicalStatus.BACKLOG),
    ("done", CanonicalStatus.DONE),
    ("close", CanonicalStatus.DONE),
    ("resolve", CanonicalStatus.DONE),
    ("complete", CanonicalStatus.DONE),
    ("merge", CanonicalStatus.DONE),
    ("todo", CanonicalStatus.TODO),
    ("open", CanonicalStatus.TODO),
    ("ready", CanonicalStatus.TODO),
]

DEFAULT_STATUS = CanonicalStatus.TODO

_PUNCT_RE = re.compile(r"[_\-/\\]+")
_WS_RE = re.compile(r"\s+")


def _normalize_key(raw: str) -> str:
    """Приводит сырую строку к канонической форме для поиска."""
    text = raw.strip().lower()
    text = _PUNCT_RE.sub(" ", text)
    # Убираем апострофы/прочую пунктуацию (won't -> wont).
    text = re.sub(r"[^a-z0-9 ]+", "", text)
    text = _WS_RE.sub(" ", text).strip()
    return text


def normalize_status(raw: str | None) -> CanonicalStatus:
    """Сводит сырой статус к :class:`CanonicalStatus`.

    Пустое/None значение трактуется как ``BACKLOG`` (элемент ещё не в работе).
    Неизвестный непустой статус — как ``TODO`` (см. :data:`DEFAULT_STATUS`).
    """
    if raw is None or not raw.strip():
        return CanonicalStatus.BACKLOG

    key = _normalize_key(raw)
    if key in _EXACT:
        return _EXACT[key]

    for needle, status in _KEYWORDS:
        if needle in key:
            return status

    return DEFAULT_STATUS
