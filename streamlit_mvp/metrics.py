"""Локальный расчёт ядра метрик для Streamlit-MVP (без зависимости от backend)."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

# Маппинг по умолчанию: логическое поле -> имя колонки CSV.
DEFAULT_MAPPING: dict[str, str] = {
    "status": "status",
    "type": "type",
    "story_points": "story_points",
    "sprint": "sprint",
    "created_at": "created_at",
    "closed_at": "closed_at",
}

# Синонимы статусов -> канонические стадии.
_STATUS_SYNONYMS = {
    "backlog": "backlog",
    "todo": "todo",
    "to do": "todo",
    "open": "todo",
    "in progress": "in_progress",
    "in development": "in_progress",
    "doing": "in_progress",
    "wip": "in_progress",
    "in review": "in_review",
    "review": "in_review",
    "code review": "in_review",
    "qa": "in_review",
    "done": "done",
    "closed": "done",
    "resolved": "done",
    "merged": "done",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "wont fix": "cancelled",
    "rejected": "cancelled",
}

_KEYWORDS = [
    ("cancel", "cancelled"),
    ("review", "in_review"),
    ("progress", "in_progress"),
    ("develop", "in_progress"),
    ("backlog", "backlog"),
    ("done", "done"),
    ("close", "done"),
    ("resolve", "done"),
    ("todo", "todo"),
    ("open", "todo"),
]


def canonical_status(raw: Any) -> str:
    """Нормализует сырой статус в каноническую стадию."""
    if raw is None or (isinstance(raw, float) and math.isnan(raw)):
        return "backlog"
    key = str(raw).strip().lower().replace("_", " ").replace("-", " ")
    key = " ".join(key.split())
    if not key:
        return "backlog"
    if key in _STATUS_SYNONYMS:
        return _STATUS_SYNONYMS[key]
    for needle, status in _KEYWORDS:
        if needle in key:
            return status
    return "todo"


def lead_time_days(row: pd.Series, mapping: dict[str, str | None]) -> float | None:
    """Lead time строки в днях (created_at → closed_at) для завершённых задач."""
    created_col = mapping.get("created_at")
    closed_col = mapping.get("closed_at")
    if not created_col or not closed_col:
        return None
    created = pd.to_datetime(row.get(created_col), errors="coerce")
    closed = pd.to_datetime(row.get(closed_col), errors="coerce")
    if pd.isna(created) or pd.isna(closed):
        return None
    days = (closed - created).total_seconds() / 86_400.0
    return days if days >= 0 else None


def percentiles(values: list[float]) -> dict[str, float | None]:
    """p50/p85/p95 методом линейной интерполяции."""
    if not values:
        return {"p50": None, "p85": None, "p95": None}
    ordered = sorted(values)

    def pct(p: float) -> float:
        if len(ordered) == 1:
            return float(ordered[0])
        rank = (p / 100) * (len(ordered) - 1)
        low, high = math.floor(rank), math.ceil(rank)
        if low == high:
            return float(ordered[low])
        return float(ordered[low] + (ordered[high] - ordered[low]) * (rank - low))

    return {"p50": pct(50), "p85": pct(85), "p95": pct(95)}


def velocity_by_sprint(df: pd.DataFrame, mapping: dict[str, str | None]) -> pd.DataFrame | None:
    """Сумма story points выполненных задач по спринтам."""
    sprint_col = mapping.get("sprint")
    points_col = mapping.get("story_points")
    if not sprint_col or not points_col:
        return None
    done = df[df["_canonical"] == "done"].copy()
    if done.empty:
        return pd.DataFrame(columns=["sprint", "completed_points", "completed_count"])
    done[points_col] = pd.to_numeric(done[points_col], errors="coerce").fillna(0)
    grouped = (
        done.groupby(sprint_col)[points_col]
        .agg(["sum", "count"])
        .reset_index()
        .rename(columns={sprint_col: "sprint", "sum": "completed_points", "count": "completed_count"})
    )
    return grouped


def defect_rate(df: pd.DataFrame, mapping: dict[str, str | None]) -> float | None:
    """Доля задач типа bug среди всех."""
    type_col = mapping.get("type")
    if not type_col or len(df) == 0:
        return None
    is_bug = df[type_col].astype(str).str.strip().str.lower() == "bug"
    return float(is_bug.sum() / len(df))
