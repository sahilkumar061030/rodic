-- Runs as the superuser during initdb, before Alembic ever connects.
-- The application role must never need this privilege.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
