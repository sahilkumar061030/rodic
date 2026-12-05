"""Test harness.

Tests run against a dedicated database (`rodic_test`) created on the fly, so
`make test` never touches the demo data. Tables come from the same metadata the
migrations use, plus the raw-SQL indexes and triggers.
"""

from __future__ import annotations

import os

# Must be set before app.core.config is imported: keeps CI offline and fast.
os.environ.setdefault("EMBEDDING_BACKEND", "hash")

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.models import Base  # noqa: E402

TEST_DB = "rodic_test"

INDEXES = [
    # No HNSW: exact cosine scan (see migration 0004_drop_hnsw and DATA_MODEL.md).
    "CREATE INDEX IF NOT EXISTS chunks_tsv_gin ON chunks USING gin (tsv)",
    "CREATE UNIQUE INDEX IF NOT EXISTS one_active_version "
    "ON document_versions (document_id) WHERE is_active",
]

TRIGGERS = [
    """
    CREATE OR REPLACE FUNCTION deny_audit_mutation() RETURNS trigger AS $$
    BEGIN RAISE EXCEPTION 'audit_log is append-only'; END $$ LANGUAGE plpgsql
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
          RAISE EXCEPTION 'active chunk % does not belong to the current version', NEW.id;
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

TABLES = (
    "feedback, messages, conversations, amendments, chunks, document_versions, "
    "documents, user_packages, packages, users, audit_log, jobs"
)


def _swap_database(url: str, database: str) -> str:
    return url.rsplit("/", 1)[0] + "/" + database


@pytest_asyncio.fixture(scope="session")
async def engine():
    admin_url = _swap_database(settings.database_url, "postgres")
    admin = create_async_engine(admin_url, isolation_level="AUTOCOMMIT")
    async with admin.connect() as connection:
        exists = await connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DB}
        )
        if not exists:
            await connection.execute(text(f'CREATE DATABASE "{TEST_DB}"'))
    await admin.dispose()

    # NullPool: pytest-asyncio runs each test in its own event loop, so a pooled
    # asyncpg connection created in one loop must never be reused in another.
    test_engine = create_async_engine(
        _swap_database(settings.database_url, TEST_DB), poolclass=NullPool
    )

    async with test_engine.begin() as connection:
        await connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await connection.run_sync(Base.metadata.create_all)
        for statement in INDEXES + TRIGGERS:
            await connection.execute(text(statement))

    yield test_engine
    await test_engine.dispose()


@pytest_asyncio.fixture
async def session(engine):
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with factory() as db:
        await db.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
        await db.commit()
        yield db


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
