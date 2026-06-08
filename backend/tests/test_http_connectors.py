"""Тесты GitHub/GitLab-коннекторов на мок-транспорте httpx (без сети)."""

import httpx
from app.connectors.github import GitHubConnector
from app.connectors.gitlab import GitLabConnector
from app.models.enums import SourceType, WorkItemType


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_github_maps_issues_and_skips_prs() -> None:
    page1 = [
        {
            "number": 1,
            "title": "Bug in login",
            "state": "closed",
            "labels": [{"name": "bug"}],
            "assignee": {"login": "alice"},
            "milestone": {"title": "Sprint 1"},
            "created_at": "2026-01-01T10:00:00Z",
            "updated_at": "2026-01-03T10:00:00Z",
            "closed_at": "2026-01-03T10:00:00Z",
        },
        {  # pull request — должен быть отфильтрован
            "number": 2,
            "title": "PR",
            "state": "open",
            "pull_request": {"url": "..."},
            "created_at": "2026-01-02T10:00:00Z",
        },
        {
            "number": 3,
            "title": "New feature",
            "state": "open",
            "labels": [],
            "assignee": None,
            "created_at": "2026-01-02T10:00:00Z",
        },
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params.get("page")
        return httpx.Response(200, json=page1 if page == "1" else [])

    connector = GitHubConnector("octo", "repo", client=_client(handler))
    items = list(connector.fetch())

    assert [i.external_id for i in items] == ["1", "3"]
    bug = items[0]
    assert bug.type == WorkItemType.BUG
    assert bug.external_key == "repo#1"
    assert bug.assignee is not None and bug.assignee.external_id == "alice"
    assert bug.sprint_name == "Sprint 1"
    # переходы: open (создан) + closed (закрыт)
    assert [t.to_status for t in bug.transitions] == ["open", "closed"]
    assert connector.source == SourceType.GITHUB


def test_github_paginates() -> None:
    full_page = [
        {"number": n, "title": f"#{n}", "state": "open", "created_at": "2026-01-01T00:00:00Z"}
        for n in range(1, 101)
    ]
    second = [
        {"number": 101, "title": "#101", "state": "open", "created_at": "2026-01-01T00:00:00Z"}
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params.get("page")
        return httpx.Response(200, json=full_page if page == "1" else second)

    items = list(GitHubConnector("o", "r", client=_client(handler)).fetch())
    assert len(items) == 101


def test_gitlab_maps_issues() -> None:
    issues = [
        {
            "iid": 7,
            "title": "Improve perf",
            "state": "closed",
            "labels": ["bug"],
            "weight": 5,
            "assignee": {"name": "Bob", "username": "bob"},
            "milestone": {"title": "M1"},
            "created_at": "2026-02-01T09:00:00Z",
            "updated_at": "2026-02-05T09:00:00Z",
            "closed_at": "2026-02-05T09:00:00Z",
        }
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params.get("page")
        assert "/api/v4/projects/42/issues" in str(request.url)
        return httpx.Response(200, json=issues if page == "1" else [])

    items = list(GitLabConnector(42, client=_client(handler)).fetch())
    assert len(items) == 1
    item = items[0]
    assert item.external_id == "7"
    assert item.external_key == "#7"
    assert item.type == WorkItemType.BUG
    assert item.story_points == 5
    assert item.assignee is not None and item.assignee.name == "Bob"
    assert item.sprint_name == "M1"
    assert [t.to_status for t in item.transitions] == ["opened", "closed"]
