"""Семантический подбор похожих оценок из корпуса (pgvector, косинус)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.llm.client import LLMClient
from app.models.estimate import EstimateExample


def retrieve_similar(
    db: Session, llm: LLMClient, requirement_text: str, top_k: int = 5
) -> list[tuple[EstimateExample, float]]:
    """Возвращает top-K похожих примеров и их косинусную дистанцию.

    Требует Postgres с pgvector (оператор ``<=>``). В тестах подменяется фейком.
    """
    if top_k <= 0:
        return []
    query_vec = llm.embed_one(requirement_text)
    distance = EstimateExample.embedding.cosine_distance(query_vec)
    stmt = (
        select(EstimateExample, distance.label("distance"))
        .where(EstimateExample.embedding.is_not(None))
        .order_by(distance)
        .limit(top_k)
    )
    return [(row[0], float(row[1])) for row in db.execute(stmt).all()]
