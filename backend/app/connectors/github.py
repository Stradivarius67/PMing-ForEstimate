"""Коннектор GitHub Issues / Projects."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from typing import Any

import httpx

from app.connectors.base import Connector, MemberDTO, TransitionDTO, WorkItemDTO, register_connector
from app.models.enums import SourceType, WorkItemType

_TYPE_LABELS = {
    "bug": WorkItemType.BUG,
    "epic": WorkItemType.EPIC,
    "story": WorkItemType.STORY,
    "task": WorkItemType.TASK,
    "subtask": WorkItemType.SUBTASK,
}


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _type_from_labels(labels: list[dict[str, Any]]) -> WorkItemType:
    names = {(lbl.get("name") or "").lower() for lbl in labels}
    for name, item_type in _TYPE_LABELS.items():
        if name in names:
            return item_type
    return WorkItemType.TASK


@register_connector
class GitHubConnector(Connector):
    """Загружает issue (исключая pull request'ы) из репозитория GitHub.

    Для тестируемости HTTP-клиент можно передать снаружи (``client``).
    """

    source = SourceType.GITHUB

    def __init__(
        self,
        owner: str,
        repo: str,
        token: str | None = None,
        *,
        state: str = "all",
        client: httpx.Client | None = None,
        base_url: str = "https://api.github.com",
        per_page: int = 100,
    ) -> None:
        self._owner = owner
        self._repo = repo
        self._state = state
        self._per_page = per_page
        self._base_url = base_url.rstrip("/")

        headers = {"Accept": "application/vnd.github+json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._owns_client = client is None
        self._client = client or httpx.Client(headers=headers, timeout=30.0)
        if client is not None and token:
            self._client.headers.setdefault("Authorization", f"Bearer {token}")

    def _iter_issues(self) -> Iterator[dict[str, Any]]:
        page = 1
        path = f"{self._base_url}/repos/{self._owner}/{self._repo}/issues"
        while True:
            resp = self._client.get(
                path,
                params={"state": self._state, "per_page": self._per_page, "page": page},
            )
            resp.raise_for_status()
            batch = resp.json()
            if not batch:
                break
            yield from batch
            if len(batch) < self._per_page:
                break
            page += 1

    def _issue_to_dto(self, issue: dict[str, Any]) -> WorkItemDTO:
        number = issue["number"]
        state = issue.get("state", "open")

        assignee: MemberDTO | None = None
        gh_user = issue.get("assignee")
        if gh_user:
            assignee = MemberDTO(name=gh_user["login"], external_id=gh_user["login"])

        milestone = issue.get("milestone")
        sprint_name = milestone.get("title") if milestone else None

        created_at = _parse_dt(issue.get("created_at"))
        closed_at = _parse_dt(issue.get("closed_at"))

        # Синтетические переходы: создание -> open, закрытие -> closed.
        transitions: list[TransitionDTO] = []
        if created_at:
            transitions.append(TransitionDTO(to_status="open", transitioned_at=created_at))
        if closed_at:
            transitions.append(
                TransitionDTO(from_status="open", to_status="closed", transitioned_at=closed_at)
            )

        return WorkItemDTO(
            external_id=str(number),
            external_key=f"{self._repo}#{number}",
            title=issue.get("title", ""),
            type=_type_from_labels(issue.get("labels", [])),
            raw_status=state,
            assignee=assignee,
            sprint_name=sprint_name,
            created_at=created_at,
            source_updated_at=_parse_dt(issue.get("updated_at")),
            closed_at=closed_at,
            transitions=transitions,
        )

    def fetch(self) -> Iterator[WorkItemDTO]:
        try:
            for issue in self._iter_issues():
                # Pull request'ы приходят в том же эндпоинте — отфильтровываем.
                if "pull_request" in issue:
                    continue
                yield self._issue_to_dto(issue)
        finally:
            if self._owns_client:
                self._client.close()
