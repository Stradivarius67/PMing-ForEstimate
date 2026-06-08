"""Entrypoint RQ-воркера: ``python -m app.worker``.

Слушает очередь синхронизации и выполняет фоновые задачи.
Запуск в Docker: см. сервис ``worker`` в infra/docker-compose.yml.
"""

from __future__ import annotations

from rq import Worker

# Импорт ради регистрации коннекторов в CONNECTOR_REGISTRY на стороне воркера.
import app.connectors  # noqa: F401
from app.tasks.queue import DEFAULT_QUEUE, get_queue, get_redis


def main() -> None:
    connection = get_redis()
    queue = get_queue(connection, name=DEFAULT_QUEUE)
    worker = Worker([queue], connection=connection)
    worker.work(with_scheduler=True)


if __name__ == "__main__":
    main()
