"""Коннектор GitLab Issues."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from typing import Any

import httpx

from app.connectors.base import Connector, MemberDTO, TransitionDTO, WorkItemDTO, register_connector
from app.models.enums import SourceType, WorkItemType


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _type_from_labels(labels: list[str]) -> WorkItemType:
    lowered = {label.lower() for label in labels}
    if "bug" in lowered:
        return WorkItemType.BUG
    if "epic" in lowered:
        return WorkItemType.EPIC
    if "story" in lowered:
        return WorkItemType.STORY
    return WorkItemType.TASK


@register_connector
class GitLabConnector(Connector):
    """Загружает issue проекта GitLab через REST API v4.

    ``project_id`` — числовой id или url-encoded путь (``group%2Fproject``).
    HTTP-клиент можно передать снаружи для тестов.
    """

    source = SourceType.GITLAB

    def __init__(
        self,
        project_id: str | int,
        token: str | None = None,
        *,
        base_url: str = "https://gitlab.com",
        client: httpx.Client | None = None,
        per_page: int = 100,
    ) -> None:
        self._project_id = project_id
        self._per_page = per_page
        self._base_url = base_url.rstrip("/")

        headers = {}
        if token:
            headers["PRIVATE-TOKEN"] = token
        self._owns_client = client is None
        self._client = client or httpx.Client(headers=headers, timeout=30.0)
        if client is not None and token:
            self._client.headers.setdefault("PRIVATE-TOKEN", token)

    def _iter_issues(self) -> Iterator[dict[str, Any]]:
        page = 1
        path = f"{self._base_url}/api/v4/projects/{self._project_id}/issues"
        while True:
            resp = self._client.get(path, params={"per_page": self._per_page, "page": page})
            resp.raise_for_status()
            batch = resp.json()
            if not batch:
                break
            yield from batch
            if len(batch) < self._per_page:
                break
            page += 1

    def _issue_to_dto(self, issue: dict[str, Any]) -> WorkItemDTO:
        iid = issue["iid"]
        state = issue.get("state", "opened")

        assignee: MemberDTO | None = None
        gl_user = issue.get("assignee")
        if gl_user:
            assignee = MemberDTO(
                name=gl_user.get("name") or gl_user.get("username", ""),
                external_id=gl_user.get("username"),
            )

        milestone = issue.get("milestone")
        sprint_name = milestone.get("title") if milestone else None

        created_at = _parse_dt(issue.get("created_at"))
        closed_at = _parse_dt(issue.get("closed_at"))

        transitions: list[TransitionDTO] = []
        if created_at:
            transitions.append(TransitionDTO(to_status="opened", transitioned_at=created_at))
        if closed_at:
            transitions.append(
                TransitionDTO(from_status="opened", to_status="closed", transitioned_at=closed_at)
            )

        return WorkItemDTO(
            external_id=str(iid),
            external_key=f"#{iid}",
            title=issue.get("title", ""),
            type=_type_from_labels(issue.get("labels", [])),
            raw_status=state,
            story_points=issue.get("weight"),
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
                yield self._issue_to_dto(issue)
        finally:
            if self._owns_client:
                self._client.close()
