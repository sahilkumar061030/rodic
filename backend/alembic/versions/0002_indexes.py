"""Indexes SQLAlchemy cannot express: HNSW, GIN and a partial unique index.

Revision ID: 0002
Revises: 0001
"""

from __future__ import annotations

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

STATEMENTS = [
    "CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw ON chunks "
    "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)",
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
    "DROP INDEX IF EXISTS chunks_embedding_hnsw",
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    for statement in DOWN:
        op.execute(statement)
