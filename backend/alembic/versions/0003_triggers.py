"""Database-enforced invariants: append-only audit log, and an active chunk must
belong to its document's current version.

Revision ID: 0003
Revises: 0002
"""

from __future__ import annotations

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

UPGRADE = [
    """
    CREATE OR REPLACE FUNCTION deny_audit_mutation() RETURNS trigger AS $$
    BEGIN
      RAISE EXCEPTION 'audit_log is append-only';
    END $$ LANGUAGE plpgsql
    """,
    "DROP TRIGGER IF EXISTS audit_no_write ON audit_log",
    """
    CREATE TRIGGER audit_no_write BEFORE UPDATE OR DELETE ON audit_log
      FOR EACH ROW EXECUTE FUNCTION deny_audit_mutation()
    """,
    """
    CREATE OR REPLACE FUNCTION assert_chunk_current() RETURNS trigger AS $$
    BEGIN
      IF NEW.is_active THEN
        IF NOT EXISTS (
          SELECT 1 FROM documents d
          WHERE d.id = NEW.document_id
            AND d.current_version_id = NEW.document_version_id
        ) THEN
          RAISE EXCEPTION 'active chunk % does not belong to the current version',
            NEW.id;
        END IF;
      END IF;
      RETURN NEW;
    END $$ LANGUAGE plpgsql
    """,
    "DROP TRIGGER IF EXISTS chunk_must_be_current ON chunks",
    """
    CREATE TRIGGER chunk_must_be_current BEFORE INSERT OR UPDATE ON chunks
      FOR EACH ROW EXECUTE FUNCTION assert_chunk_current()
    """,
]

DOWNGRADE = [
    "DROP TRIGGER IF EXISTS chunk_must_be_current ON chunks",
    "DROP FUNCTION IF EXISTS assert_chunk_current()",
    "DROP TRIGGER IF EXISTS audit_no_write ON audit_log",
    "DROP FUNCTION IF EXISTS deny_audit_mutation()",
]


def upgrade() -> None:
    for statement in UPGRADE:
        op.execute(statement)


def downgrade() -> None:
    for statement in DOWNGRADE:
        op.execute(statement)
