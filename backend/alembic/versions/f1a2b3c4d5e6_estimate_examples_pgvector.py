"""estimate examples + pgvector

Revision ID: f1a2b3c4d5e6
Revises: ef8bfcfb49d9
Create Date: 2026-06-17 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector


# revision identifiers, used by Alembic.
revision: str = 'f1a2b3c4d5e6'
down_revision: Union[str, None] = 'ef8bfcfb49d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

EMBED_DIM = 1024


def upgrade() -> None:
    # Расширение pgvector для хранения и поиска эмбеддингов.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        'estimate_examples',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=512), nullable=False),
        sa.Column('requirement_text', sa.Text(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('meta', sa.JSON(), nullable=False),
        sa.Column('embedding', Vector(EMBED_DIM), nullable=True),
        sa.Column(
            'ingested_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('(CURRENT_TIMESTAMP)'),
            nullable=False,
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('(CURRENT_TIMESTAMP)'),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint('id'),
    )

    # HNSW-индекс по косинусной близости для быстрого поиска похожих оценок.
    op.execute(
        "CREATE INDEX ix_estimate_examples_embedding "
        "ON estimate_examples USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_estimate_examples_embedding")
    op.drop_table('estimate_examples')
    # Расширение vector намеренно не удаляем — оно может использоваться ещё где-то.
