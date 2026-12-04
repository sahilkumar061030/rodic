"""Initial schema.

The ORM models are the single source of truth for table shape; this migration
materialises them so a fresh database needs one command. Indexes that
SQLAlchemy cannot express (HNSW, GIN, partial unique) follow in 0002.

Revision ID: 0001
Revises:
"""

from __future__ import annotations

from alembic import op
from app.models import Base

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Runs at initdb too (docker/postgres/init), but a bare database needs it.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
