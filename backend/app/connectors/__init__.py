"""Слой коннекторов: единый интерфейс загрузки данных из разных источников.

Используется паттерн «Стратегия»: :class:`~app.connectors.base.Connector` —
интерфейс стратегии, а конкретные коннекторы (CSV, GitHub, GitLab) — реализации.
Реестр :data:`~app.connectors.base.CONNECTOR_REGISTRY` сопоставляет
:class:`~app.models.enums.SourceType` с классом коннектора.
"""

from app.connectors.base import (
    CONNECTOR_REGISTRY,
    Connector,
    MemberDTO,
    TransitionDTO,
    WorkItemDTO,
    register_connector,
)

# Импорт конкретных коннекторов наполняет CONNECTOR_REGISTRY (side-effect).
from app.connectors.csv_connector import CsvConnector
from app.connectors.github import GitHubConnector
from app.connectors.gitlab import GitLabConnector

__all__ = [
    "CONNECTOR_REGISTRY",
    "Connector",
    "MemberDTO",
    "TransitionDTO",
    "WorkItemDTO",
    "register_connector",
    "CsvConnector",
    "GitHubConnector",
    "GitLabConnector",
]
