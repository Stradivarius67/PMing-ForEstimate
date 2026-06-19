"""Ингест примеров в корпус оценок: эмбеддинг требования + сохранение."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.estimation.schemas import ExampleIn
from app.llm.client import LLMClient
from app.models.estimate import EstimateExample


def ingest_example(db: Session, llm: LLMClient, data: ExampleIn) -> EstimateExample:
    """Считает эмбеддинг требования и сохраняет пример в корпус (RAG)."""
    embedding = llm.embed_one(data.requirement_text)
    example = EstimateExample(
        title=data.title,
        requirement_text=data.requirement_text,
        content=data.content,
        meta=data.meta or {},
        embedding=embedding,
    )
    db.add(example)
    db.commit()
    db.refresh(example)
    return example
