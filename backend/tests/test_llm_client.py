"""Тесты клиента LLM/эмбеддингов — без обращения к реальной модели (httpx mock)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from app.llm.client import LLMClient, LLMError


def _client(handler: Callable[[httpx.Request], httpx.Response]) -> LLMClient:
    transport = httpx.MockTransport(handler)
    http = httpx.Client(transport=transport, base_url="http://test")
    return LLMClient(client=http)


def test_embed_parses_embeddings() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/embed"
        return httpx.Response(200, json={"embeddings": [[0.1, 0.2, 0.3]]})

    with _client(handler) as client:
        vectors = client.embed(["привет"])
    assert vectors == [[0.1, 0.2, 0.3]]


def test_chat_returns_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/chat"
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "ок"}})

    with _client(handler) as client:
        message = client.chat([{"role": "user", "content": "оцени проект"}])
    assert message["content"] == "ок"


def test_embed_error_raises_llm_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    with _client(handler) as client, pytest.raises(LLMError):
        client.embed(["x"])


def test_health_reports_present_models() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/tags"
        return httpx.Response(
            200, json={"models": [{"name": "qwen3:4b"}, {"name": "bge-m3:latest"}]}
        )

    with _client(handler) as client:
        health = client.health()
    assert health["available"] is True
    assert health["llm_present"] is True
    assert health["embed_present"] is True


def test_health_unavailable_when_server_down() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    with _client(handler) as client:
        health = client.health()
    assert health["available"] is False
    assert health["llm_present"] is False
