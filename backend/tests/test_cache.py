"""Тесты кеша агрегатов метрик (fakeredis)."""

from __future__ import annotations

import fakeredis
from app.cache import build_key, cached, invalidate_project


def test_cache_hit_avoids_recompute() -> None:
    fake = fakeredis.FakeStrictRedis()
    calls = {"n": 0}

    def compute() -> dict[str, int]:
        calls["n"] += 1
        return {"value": calls["n"]}

    key = build_key("lead_time", 1, {"team_id": None})

    first = cached(key, compute, client=fake, enabled=True, ttl=300)
    second = cached(key, compute, client=fake, enabled=True, ttl=300)

    assert first == {"value": 1}
    assert second == {"value": 1}  # из кеша, не пересчитано
    assert calls["n"] == 1


def test_disabled_cache_always_computes() -> None:
    fake = fakeredis.FakeStrictRedis()
    calls = {"n": 0}

    def compute() -> int:
        calls["n"] += 1
        return calls["n"]

    key = build_key("velocity", 1, {})
    cached(key, compute, client=fake, enabled=False)
    cached(key, compute, client=fake, enabled=False)
    assert calls["n"] == 2


def test_invalidate_project_clears_keys() -> None:
    fake = fakeredis.FakeStrictRedis()

    def compute() -> int:
        return 42

    cached(build_key("lead_time", 7, {"a": 1}), compute, client=fake, enabled=True)
    cached(build_key("velocity", 7, {"a": 2}), compute, client=fake, enabled=True)
    cached(build_key("lead_time", 8, {}), compute, client=fake, enabled=True)

    removed = invalidate_project(7, client=fake)
    assert removed == 2
    # ключ другого проекта остался
    assert invalidate_project(8, client=fake) == 1


def test_build_key_is_deterministic_and_param_sensitive() -> None:
    k1 = build_key("lead_time", 1, {"team_id": 1, "sprint_id": None})
    k2 = build_key("lead_time", 1, {"sprint_id": None, "team_id": 1})
    k3 = build_key("lead_time", 1, {"team_id": 2, "sprint_id": None})
    assert k1 == k2  # порядок ключей не важен
    assert k1 != k3  # разные параметры -> разные ключи
