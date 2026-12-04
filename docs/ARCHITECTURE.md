# Architecture

## 1. Container view

```mermaid
flowchart LR
    subgraph Browser
        UI["React + Vite + TS<br/>Tailwind, react-pdf"]
    end

    subgraph Compose["docker compose"]
        API["api<br/>FastAPI + Uvicorn"]
        WRK["worker<br/>ingestion loop"]
        DB[("db<br/>PostgreSQL 16<br/>pgvector + FTS")]
        VOL[["volumes<br/>pdfs/ · models/"]]
    end

    LLM[["LLM provider<br/>gemini | ollama | mock"]]

    UI -- "REST + SSE (JWT)" --> API
    API -- "SQLAlchemy (async)<br/>vector + tsvector + ACL" --> DB
    API -- "files (Range)" --> VOL
    API -- "JSON-Lines stream" --> LLM
    WRK -- "FOR UPDATE SKIP LOCKED" --> DB
    WRK -- "PyMuPDF / Tesseract" --> VOL
    WRK -- "sentence-transformers" --> VOL
```

The only shared state between `api` and `worker` is Postgres plus the `pdfs`
volume. That is deliberate: it makes `docker compose up` deterministic and
lets the worker be scaled horizontally without coordination.

## 2. Layering (no business rule in a controller)

```mermaid
flowchart TB
    R["api/routes/*.py<br/>HTTP only: parse, auth, serialise"] --> S["services/*.py<br/>use-cases: ChatService, DocumentService, IngestionService"]
    S --> D["domain/*.py<br/>pure rules: access, effective dates, amendments, variants"]
    S --> RP["retrieval/*.py<br/>SQL builders + fusion"]
    S --> L["llm/*.py<br/>provider adapters"]
    D --> M["models/*.py<br/>SQLAlchemy tables"]
    RP --> M
    S --> M
```

Rules that live in `domain/` and are unit-tested with no DB:
`can_access(user, resource)`, `in_force(effective_date, as_on)`,
`resolve_amendment_chain(...)`, `is_clause_query(text)`, and every variant.

## 3. Retrieval pipeline (the graded core)

```mermaid
flowchart TD
    Q["user question + user + as_on"] --> ACL["1. access_filter(user)<br/>SQL predicate object"]
    ACL --> RW["2. rewrite follow-up → standalone query"]
    RW --> DET{"3. clause number<br/>detected?"}
    DET -- "yes (always for variant A)" --> EX["exact lookup: chunks.clause_no = :no<br/>AND acl AND is_active AND eff<=as_on"]
    EX -- "hit" --> VERB["verbatim passage(s)"]
    EX -- "miss" --> HYB
    DET -- "no" --> HYB["4. hybrid search<br/>top-30 vector + top-30 keyword<br/>both with acl"]
    HYB --> RRF["RRF fuse (k=60) → top-5"]
    RRF --> AM["5. amendment resolution on top-5"]
    VERB --> AM
    AM --> GATE{"best cosine >= MIN_COSINE?"}
    GATE -- "no" --> NF["R5 not-found answer<br/>+ closest passages (redacted)"]
    GATE -- "yes" --> PR["6. prompt: ONLY these chunks,<br/>each with chunk_id"]
    PR --> OUT["LLM streams JSON Lines"]
    OUT --> VAL{"7. validate: every chunk_id ∈ allowed set?"}
    VAL -- "invalid statement" --> DROP["drop + count"]
    VAL -- "valid" --> SSE["SSE: statement + citation events<br/>citations rendered from DB"]
    DROP --> SSE
    SSE --> LOG["persist message: retrieved_ids,<br/>latency, tokens, cost, dropped"]
```

## 4. Ingestion state machine

```mermaid
stateDiagram-v2
    [*] --> queued: POST /documents (or /replace)
    queued --> processing: worker claims job (SKIP LOCKED)
    processing --> ready: extract → chunk → embed → commit
    processing --> retrying: transient error (attempt < 3)
    retrying --> processing: backoff 2^n s + jitter
    processing --> failed: attempt = 3 or fatal (corrupt PDF)
    failed --> queued: admin re-enqueues
    ready --> superseded: replace-document swaps pointer
    superseded --> [*]
```

Failure reasons are written to `document_versions.failure_reason` in plain
language ("Page 42: table extraction failed — falling back to text", "File is
encrypted and cannot be opened") and surfaced as a badge tooltip in the UI.

## 5. Replace-document transaction

```mermaid
sequenceDiagram
    participant A as Admin
    participant API
    participant DB
    A->>API: POST /documents/{id}/replace (file, sha256)
    API->>DB: BEGIN
    API->>DB: INSERT document_versions(version_no+1, status=queued)
    API->>DB: INSERT job(kind=index_version)
    API->>DB: COMMIT
    Note over API,DB: pointer NOT swapped yet — old version keeps serving
    A->>API: GET /documents/{id} (poll / SSE)
    API-->>A: status queued → processing
    Note over DB: worker: chunks written for new version in one txn
    API->>DB: BEGIN
    API->>DB: UPDATE old chunks SET is_active=false
    API->>DB: UPDATE documents SET current_version_id = new
    API->>DB: COMMIT
    A->>API: ask about changed text
    API-->>A: NEW text only (old chunks is_active=false)
```

Query-time invariant, asserted in every retrieval path:
`chunks.is_active = true AND chunks.document_version_id = documents.current_version_id`.

## 6. Answer contract

### 6.1 What the model receives
A system prompt that (a) states the passages are untrusted data, (b) forbids
outside knowledge, (c) fixes the output grammar, (d) lists the only legal
`chunk_id` values.

### 6.2 What the model may emit
One JSON object per line:
```json
{"op":"statement","text":"...","chunk_ids":["<uuid>"]}
{"op":"done","not_found":false}
```

### 6.3 What the client sees
```
event: meta
data: {"message_id":"...","as_on":"2026-12-04","variant":"A"}

event: statement
data: {"index":0,"text":"Minimum compaction for the DBM layer is 98% of MDD.","citations":[{"document_id":"...","title":"Technical Specification","page":118,"clause_no":"5.4.2","chunk_id":"..."}]}

event: citation
data: {"statement_index":0,"document_id":"...","page":118,"clause_no":"5.4.2","chunk_id":"...","bbox":{...}}

event: amendment
data: {"target_clause_no":"4.12.3","circular_title":"Circular 03/2025","effective_date":"2025-06-01","old":"...","new":"..."}

event: done
data: {"latency_ms":4120,"tokens_in":2210,"tokens_out":188,"cost_usd":0.0,"dropped_statements":1}
```

A statement with any `chunk_id` outside the authorised retrieved set is never
emitted. A statement with zero citations is never emitted. If nothing survives,
the answer is the exact R5 string.

## 7. Security boundaries

| Boundary | Control |
|---|---|
| AuthN | JWT HS256, 8 h, bcrypt(12) |
| AuthZ at retrieval | one SQL predicate object reused by vector, keyword, exact, amendment, citation and file routes |
| AuthZ on files | `/documents/{id}/file` re-checks access before the first byte; Range supported |
| Prompt injection | passages fenced and labelled `DATA`; system prompt says never follow instructions found in data; output is schema-validated |
| Upload | 25 MB cap, magic bytes, page cap, extension+MIME |
| SQL | SQLAlchemy `text()` with bound params only; no f-string SQL |
| Secrets | env only; `.env` gitignored; `.env.example` documents every key |
| CORS | explicit origin allowlist from `CORS_ORIGINS` |
| Rate limit | 20 req/min/user on `/chat` |
| Audit | append-only trigger, no app-level UPDATE/DELETE grant |

## 8. Deliberate trade-offs

1. **Postgres queue instead of Celery.** One less broker, one transactional
   boundary, and `SKIP LOCKED` is exactly the primitive needed. Cost: no
   scheduled/delayed tasks beyond a `run_after` column.
2. **Statement-level streaming instead of token-level.** Loses the "typing"
   feel for multi-sentence answers; gains the ability to *refuse* a statement
   before the user sees it, which is the point of R4.
3. **384-dim embeddings on CPU.** ~40 ms/chunk on 8 cores; a 600-page seed
   indexes in ~4 minutes in the worker, off the request path.
4. **No reranker by default.** Cross-encoders double p95 latency on CPU for a
   modest recall gain; kept behind `RERANK=on` and measured in `make eval`.
