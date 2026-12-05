"""Indexes SQLAlchemy cannot express: GIN and a partial unique index.

Revision ID: 0002
Revises: 0001
"""

from __future__ import annotations

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

# No vector index on purpose. pgvector's HNSW scan returned wrong neighbours on
# this corpus (a query identical to clause 4.12.3's embedding surfaced an
# unrelated filler chunk), while an exact scan over ~10k chunks takes ~40 ms.
# Correctness wins: the vector arm is an exact cosine scan.
STATEMENTS = [
    "CREATE INDEX IF NOT EXISTS chunks_tsv_gin ON chunks USING gin (tsv)",
    "CREATE UNIQUE INDEX IF NOT EXISTS one_active_version "
    "ON document_versions (document_id) WHERE is_active",
    "CREATE INDEX IF NOT EXISTS chunks_id_active ON chunks (id) "
    "INCLUDE (document_id, document_version_id)",
]

DOWN = [
    "DROP INDEX IF EXISTS chunks_id_active",
    "DROP INDEX IF EXISTS one_active_version",
    "DROP INDEX IF EXISTS chunks_tsv_gin",
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    for statement in DOWN:
        op.execute(statement)
