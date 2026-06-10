"""Наблюдаемость: настройка логирования и (опционально) Sentry."""

from __future__ import annotations

import logging

from app.core.config import Settings, get_settings

_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def setup_logging(settings: Settings | None = None) -> None:
    """Конфигурирует корневой логгер по уровню из настроек."""
    settings = settings or get_settings()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(level=level, format=_LOG_FORMAT)


def init_sentry(settings: Settings | None = None) -> bool:
    """Инициализирует Sentry, если задан DSN. Возвращает True при инициализации.

    Импорт sentry_sdk ленивый: пакет нужен только когда DSN задан.
    """
    settings = settings or get_settings()
    if not settings.sentry_dsn:
        return False
    try:
        import sentry_sdk
    except ImportError:
        logging.getLogger(__name__).warning(
            "SENTRY_DSN задан, но пакет sentry-sdk не установлен — Sentry отключён."
        )
        return False

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        traces_sample_rate=0.1,
    )
    return True
