# Data model

One PostgreSQL 16 database holds relational data, vectors (`pgvector`) and
keyword search (`tsvector`). This is what lets a single `WHERE` clause carry the
access filter into *both* retrieval arms (R7).

## 1. ERD

```mermaid
erDiagram
    USERS ||--o{ USER_PACKAGES : "assigned"
    PACKAGES ||--o{ USER_PACKAGES : "covers"
    USERS ||--o{ DOCUMENTS : "created_by"
    USERS ||--o{ CONVERSATIONS : "owns"
    CONVERSATIONS ||--o{ MESSAGES : "contains"
    MESSAGES ||--o{ FEEDBACK : "rated by"
    USERS ||--o{ FEEDBACK : "gives"
    USERS ||--o{ AUDIT_LOG : "actor"

    DOCUMENTS ||--o{ DOCUMENT_VERSIONS : "versions"
    DOCUMENTS ||--o| DOCUMENT_VERSIONS : "current_version"
    DOCUMENT_VERSIONS ||--o{ CHUNKS : "indexed into"
    DOCUMENTS ||--o{ CHUNKS : "denormalised"
    DOCUMENTS ||--o{ AMENDMENTS : "amended by (circular)"
    DOCUMENTS ||--o{ AMENDMENTS : "amends (target)"
    PACKAGES ||--o{ DOCUMENTS : "scopes"
    PACKAGES ||--o{ CHUNKS : "scopes"

    USERS {
        uuid id PK
        citext email UK
        text password_hash
        text role "admin|engineer|head_office"
        text name
        timestamptz created_at
    }
    PACKAGES {
        uuid id PK
        text code UK "PKG-1..PKG-4"
        text name
    }
    USER_PACKAGES {
        uuid user_id FK
        uuid package_id FK
    }
    DOCUMENTS {
        uuid id PK
        text title
        text doc_type "contract|specification|quality_manual|minutes|circular"
        int authority "1..5, lower wins"
        date issue_date
        date effective_date
        uuid package_scope FK "NULL = all"
        uuid current_version_id FK
        text status "queued|processing|ready|failed"
        text status_reason
        uuid created_by FK
        timestamptz created_at
    }
    DOCUMENT_VERSIONS {
        uuid id PK
        uuid document_id FK
        int version_no
        text file_path
        char64 sha256 UK "per document"
        bool is_active
        text status "queued|processing|ready|failed"
        text failure_reason
        timestamptz uploaded_at
        timestamptz indexed_at
        int page_count
    }
    CHUNKS {
        uuid id PK
        uuid document_version_id FK
        uuid document_id FK
        int page_start
        int page_end
        text clause_no "nullable, indexed"
        text chunk_type "text|table|ocr"
        text content
        jsonb table_json
        uuid package_scope FK "copied from document"
        date effective_date "copied from document"
        bool is_active
        vector384 embedding
        tsvector tsv "GENERATED STORED"
        jsonb bbox_json
        int token_count
    }
    AMENDMENTS {
        uuid id PK
        uuid circular_document_id FK
        uuid target_document_id FK
        text target_clause_no "nullable for whole-document"
        text change_type "modify|insert|delete"
        date effective_date
        text change_summary
        text old_text
        text new_text
        uuid superseded_by FK "chain to later circular"
        timestamptz created_at
    }
    CONVERSATIONS {
        uuid id PK
        uuid user_id FK
        text title
        date as_on
        timestamptz created_at
    }
    MESSAGES {
        uuid id PK
        uuid conversation_id FK
        text role "user|assistant"
        text content
        jsonb citations_json
        uuid[] retrieved_ids
        int latency_ms
        int tokens_in
        int tokens_out
        bigint cost_micro_usd
        int dropped_statements
        bool not_found
        bool degraded
        timestamptz created_at
    }
    FEEDBACK {
        uuid id PK
        uuid message_id FK
        uuid user_id FK
        text rating "up|down"
        text comment
        timestamptz created_at
    }
    AUDIT_LOG {
        bigint id PK
        uuid actor_id
        text action
        text entity
        text entity_id
        jsonb old_value
        jsonb new_value
        timestamptz at
    }
```

## 2. Indexes and why each exists

| Index | Purpose |
|---|---|
| _none on `embedding`_ | The vector arm is an exact cosine scan. An HNSW index was tried and removed: `pgvector` returned the wrong neighbours on this corpus (a query built from clause 4.12.3's own embedding surfaced an unrelated filler chunk), while the exact scan over ~10k chunks answers in ~40 ms. See migration `0004_drop_hnsw`. |
| `chunks_tsv_gin ON chunks USING gin (tsv)` | Keyword arm (`websearch_to_tsquery`). |
| `chunks_doc_clause ON chunks (document_id, clause_no)` | Variant A exact lookup and amendment joins; the single most latency-critical index. |
| `chunks_scope ON chunks (package_scope)` | ACL predicate; partial index `WHERE is_active` added because inactive rows are never queried. |
| `chunks_active_eff ON chunks (is_active, effective_date)` | As-on filter (variant C) and replace-document sweeps. |
| `chunks_version_active ON chunks (document_version_id) WHERE is_active` | Replace transaction's bulk update. |
| `chunks_id_active ON chunks (id) INCLUDE (document_id, is_active)` | Citation validation: resolve `chunk_id` → metadata without a heap fetch. |
| `amendments_target ON amendments (target_document_id, target_clause_no, effective_date)` | Amendment resolution on the retrieved top-5. |
| `documents_scope_status ON documents (package_scope, status)` | Admin list + status polling. |
| `jobs_ready ON jobs (run_after) WHERE status='queued'` | `SKIP LOCKED` claim path. |
| `messages_conv ON messages (conversation_id, created_at)` | History window for follow-up rewriting. |
| `feedback_rating_at ON feedback (rating, created_at DESC)` | Admin feedback filters. |

HNSW is built **after** seed ingestion (`CREATE INDEX` in migration, then
`REINDEX` at end of seed) so initial load is not slowed by incremental graph
maintenance.

## 3. Invariants enforced in the database

```sql
-- 1. Only one active version per document
CREATE UNIQUE INDEX one_active_version
  ON document_versions (document_id) WHERE is_active;

-- 2. chunks pointer sanity: an active chunk must belong to the current version
--    (enforced by trigger, not just app code)
CREATE OR REPLACE FUNCTION assert_chunk_current() RETURNS trigger AS $$
BEGIN
  IF NEW.is_active THEN
    IF NOT EXISTS (SELECT 1 FROM documents d
                   WHERE d.id = NEW.document_id
                     AND d.current_version_id = NEW.document_version_id) THEN
      RAISE EXCEPTION 'active chunk % does not belong to current version', NEW.id;
    END IF;
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql;

-- 3. audit_log is append-only
CREATE OR REPLACE FUNCTION deny_audit_mutation() RETURNS trigger AS $$
BEGIN RAISE EXCEPTION 'audit_log is append-only'; END $$ LANGUAGE plpgsql;
CREATE TRIGGER audit_no_update BEFORE UPDATE OR DELETE ON audit_log
  FOR EACH ROW EXECUTE FUNCTION deny_audit_mutation();

-- 4. no version may point at a document that forgot it
ALTER TABLE document_versions
  ADD CONSTRAINT fk_version_document
  FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE;
```

## 4. Denormalisation decisions

`chunks.package_scope` and `chunks.effective_date` are **copied** from the
parent document at index time. Reason: the ACL predicate must be a plain
column comparison for the HNSW plan to stay index-only; joining `documents` in
the vector query would force a nested loop over the whole candidate set.

They are refreshed whenever `documents.package_scope` or
`documents.effective_date` changes (admin edit path), and the trigger in §3.2
catches the dangerous drift: an active chunk belonging to a non-current version.

## 5. Row-volume expectations (seed corpus)

| Table | Rows |
|---|---|
| users | 4 |
| packages | 4 |
| documents | 26 |
| document_versions | 27 (one document has a corrected v2) |
| chunks | ~1 900 (≈600 pages, ~3 chunks/page incl. tables) |
| amendments | 8 (6 primary + 2 in a chain) |
| eval questions | 26 |

## 6. Migration strategy

- `alembic/versions/0001_initial.py` — extensions assertion, enums, tables.
- `0002_indexes.py` — all indexes above (separate so the HNSW build can be
  timed and re-run).
- `0003_triggers.py` — invariant triggers and grants.
- Tests run the full chain against a throwaway schema, so a broken migration
  fails CI before it reaches the demo.
