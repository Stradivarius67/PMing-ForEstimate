"""Очередь фоновых задач поверх Redis (RQ)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from redis import Redis
from rq import Queue

from app.core.config import get_settings
from app.models.enums import SourceType

if TYPE_CHECKING:
    from rq.job import Job

#: Имя очереди по умолчанию.
DEFAULT_QUEUE = "sync"


def get_redis(url: str | None = None) -> Redis:
    """Возвращает Redis-клиент по URL из настроек (или явно переданному)."""
    return Redis.from_url(url or get_settings().redis_url)


def get_queue(
    connection: Redis | None = None,
    *,
    name: str = DEFAULT_QUEUE,
    is_async: bool = True,
) -> Queue:
    """Создаёт RQ-очередь.

    ``is_async=False`` выполняет задачи синхронно в текущем процессе — удобно
    для тестов (с fakeredis) и локальной отладки без запущенного воркера.
    """
    return Queue(name, connection=connection or get_redis(), is_async=is_async)


def enqueue_sync(
    source: SourceType | str,
    project_key: str,
    params: dict[str, Any],
    *,
    project_name: str | None = None,
    queue: Queue | None = None,
    job_timeout: int = 600,
) -> Job:
    """Ставит в очередь фоновую синхронизацию коннектора.

    ``params`` — kwargs конструктора соответствующего коннектора
    (например, ``{"owner": "octo", "repo": "demo", "token": "..."}``).
    """
    source = SourceType(source)
    q = queue or get_queue()
    # Импорт строкой по пути — чтобы воркер не тянул лишнее при импорте модуля.
    return q.enqueue(
        "app.tasks.sync.sync_connector_job",
        source=source,
        project_key=project_key,
        params=params,
        project_name=project_name,
        job_timeout=job_timeout,
    )
