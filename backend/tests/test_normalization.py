"""Тесты нормализации статусов."""

import pytest
from app.models.enums import CanonicalStatus
from app.services.normalization import normalize_status


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # точные совпадения
        ("Backlog", CanonicalStatus.BACKLOG),
        ("To Do", CanonicalStatus.TODO),
        ("TODO", CanonicalStatus.TODO),
        ("In Progress", CanonicalStatus.IN_PROGRESS),
        ("in-progress", CanonicalStatus.IN_PROGRESS),
        ("In_Review", CanonicalStatus.IN_REVIEW),
        ("Code Review", CanonicalStatus.IN_REVIEW),
        ("Done", CanonicalStatus.DONE),
        ("Closed", CanonicalStatus.DONE),
        ("Merged", CanonicalStatus.DONE),
        ("Won't Fix", CanonicalStatus.CANCELLED),
        ("Cancelled", CanonicalStatus.CANCELLED),
        # эвристика по ключевым словам
        ("Currently in development", CanonicalStatus.IN_PROGRESS),
        ("Waiting for QA review", CanonicalStatus.IN_REVIEW),
        ("Ready to start", CanonicalStatus.TODO),
        ("Product Backlog", CanonicalStatus.BACKLOG),
    ],
)
def test_normalize_known_statuses(raw: str, expected: CanonicalStatus) -> None:
    assert normalize_status(raw) == expected


def test_empty_or_none_is_backlog() -> None:
    assert normalize_status(None) == CanonicalStatus.BACKLOG
    assert normalize_status("") == CanonicalStatus.BACKLOG
    assert normalize_status("   ") == CanonicalStatus.BACKLOG


def test_unknown_status_falls_back_to_todo() -> None:
    assert normalize_status("Frobnicating") == CanonicalStatus.TODO


def test_review_takes_priority_over_progress() -> None:
    # «in review» содержит обе темы; должна победить стадия ревью.
    assert normalize_status("In Review") == CanonicalStatus.IN_REVIEW
