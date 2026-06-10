"""Тесты наблюдаемости: логирование и инициализация Sentry."""

from __future__ import annotations

import logging

from app.core.config import Settings
from app.core.observability import init_sentry, setup_logging


def test_setup_logging_sets_level() -> None:
    setup_logging(Settings(log_level="WARNING"))
    assert logging.getLogger().level == logging.WARNING
    # вернём разумный уровень, чтобы не влиять на другие тесты
    setup_logging(Settings(log_level="INFO"))


def test_init_sentry_noop_without_dsn() -> None:
    assert init_sentry(Settings(sentry_dsn=None)) is False
