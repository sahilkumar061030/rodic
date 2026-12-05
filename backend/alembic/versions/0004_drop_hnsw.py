"""Drop the HNSW vector index; the vector arm is an exact cosine scan.

pgvector's HNSW scan returned incorrect neighbours for this corpus (a query
built from clause 4.12.3's own embedding surfaced an unrelated filler chunk),
while an exact scan over the ~10k-chunk corpus answers in about 40 ms.

Revision ID: 0004
Revises: 0003
"""

from __future__ import annotations

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DROP INDEX IF EXISTS chunks_embedding_hnsw")


def downgrade() -> None:
    op.execute(
        "CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw ON chunks "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
