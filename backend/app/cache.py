"""Кеширование агрегатов метрик в Redis с мягкой деградацией.

Если Redis недоступен или кеш выключен в настройках — значение просто
вычисляется заново, без ошибок для вызывающего кода.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
from collections.abc import Callable
from typing import Any, TypeVar

from redis import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings

T = TypeVar("T")

_KEY_PREFIX = "metrics"
_redis_client: Redis | None = None


def get_cache_redis() -> Redis:
    """Лениво создаёт и кеширует Redis-клиент для кеша метрик."""
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(get_settings().redis_url)
    return _redis_client


def build_key(metric: str, project_id: int, params: dict[str, Any]) -> str:
    """Строит детерминированный ключ кеша из метрики, проекта и параметров."""
    payload = json.dumps(params, sort_keys=True, default=str)
    digest = hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]
    return f"{_KEY_PREFIX}:{project_id}:{metric}:{digest}"


def cached(
    key: str,
    compute: Callable[[], T],
    *,
    ttl: int | None = None,
    client: Redis | None = None,
    enabled: bool | None = None,
) -> T:
    """Возвращает значение из кеша или вычисляет и кладёт его в кеш.

    ``compute`` должна возвращать JSON-сериализуемое значение. При недоступности
    Redis результат вычисляется напрямую.
    """
    settings = get_settings()
    if enabled is None:
        enabled = settings.cache_enabled
    if not enabled:
        return compute()

    ttl = ttl if ttl is not None else settings.metrics_cache_ttl
    redis = client or get_cache_redis()

    try:
        raw = redis.get(key)
        if raw is not None:
            return json.loads(raw)
    except RedisError:
        return compute()

    value = compute()
    with contextlib.suppress(RedisError):
        redis.setex(key, ttl, json.dumps(value, default=str))
    return value


def invalidate_project(project_id: int, *, client: Redis | None = None) -> int:
    """Удаляет все закешированные метрики проекта. Возвращает число удалённых ключей."""
    redis = client or get_cache_redis()
    pattern = f"{_KEY_PREFIX}:{project_id}:*"
    removed = 0
    try:
        for key in redis.scan_iter(match=pattern):
            redis.delete(key)
            removed += 1
    except RedisError:
        return 0
    return removed
