# Stack guide — what to use for what, and why

Pinned versions are in `backend/pyproject.toml` and `web/package.json`.
Anything not listed here is not used.

## Backend

| Need | Tool | Why this one | Where |
|---|---|---|---|
| HTTP API | **FastAPI 0.115** | Async, pydantic-native, SSE via `StreamingResponse` | `app/main.py`, `app/api/routes/` |
| ASGI server | **Uvicorn** (1 worker) | One process keeps the in-memory rate limit correct | `backend/Dockerfile` |
| Settings | **pydantic-settings** | Typed env, fails fast with a readable error | `core/config.py` |
| ORM | **SQLAlchemy 2.0 async** (`asyncpg`) | `select()` composability lets one predicate object be reused across four queries | `models/`, `retrieval/` |
| Migrations | **Alembic** | Idempotent, testable in a throwaway schema | `alembic/versions/` |
| Validation | **pydantic v2** | Request/response schemas + the LLM output schema at the boundary | `schemas/` |
| Password hashing | **passlib[bcrypt]** | Cost 12; no plaintext ever logged | `core/security.py` |
| JWT | **python-jose** | HS256, 8 h expiry | `core/security.py` |
| PDF text + page + bbox | **PyMuPDF (fitz)** | Fastest, gives `page.get_text("dict")` with per-span bboxes (needed for highlight) *and* `find_tables()` | `ingestion/extract.py`, `tables.py` |
| OCR | **pytesseract + tesseract-ocr** | Only for pages with <40 chars of text layer | `ingestion/ocr.py` |
| Embeddings | **sentence-transformers** `BAAI/bge-small-en-v1.5` | 384-dim ⇒ matches `vector(384)`, CPU-friendly, strong on short query→passage | `ingestion/embed.py`, `retrieval/query_embed.py` |
| Vector search | **pgvector 0.7**, HNSW, `vector_cosine_ops` | In-DB ⇒ ACL is a `WHERE`, not a post-filter | `retrieval/hybrid.py` |
| Keyword search | **Postgres FTS** `tsvector` + GIN, `websearch_to_tsquery` | No Elasticsearch to operate; exact clause-number tokens work well | `retrieval/hybrid.py` |
| Fusion | **RRF (k=60)**, hand-written (20 lines) | No dependency; rank-based ⇒ no score normalisation needed | `retrieval/rrf.py` |
| Job queue | **Postgres `FOR UPDATE SKIP LOCKED`** | Transactional with the data; no Redis/Celery to run | `ingestion/queue.py`, `worker/main.py` |
| LLM transport | **httpx** (REST, no vendor SDK) | Pinned `LLM_MODEL` string, works for Gemini + Ollama with one adapter shape | `llm/gemini.py`, `llm/ollama.py` |
| Rate limit | **slowapi** | 2 lines on the chat router | `api/routes/chat.py` |
| Logging | **structlog** (JSON) | Correlate `request_id` → `job_id` → `message_id` | `core/logging.py` |
| Tests | **pytest + pytest-asyncio + httpx AsyncClient** | No live server needed for most tests | `tests/` |

## Frontend

| Need | Tool | Why | Where |
|---|---|---|---|
| Build | **Vite 5 + TypeScript** | Instant HMR | `web/` |
| Framework | **React 18** | — | `src/` |
| Styling | **Tailwind 3** | No CSS churn; consistent states | `src/index.css` |
| Server state | **TanStack Query 5** | Loading/empty/error states for free, retries, cache invalidation after upload | `src/api/queries.ts` |
| Streaming | **fetch + ReadableStream + `text/event-stream` parser** (hand-rolled, 60 lines) | `EventSource` cannot send `Authorization` headers | `src/api/sse.ts` |
| PDF | **react-pdf 9** (pdf.js 4) | Text layer + canvas overlay for bbox highlight | `components/PdfViewer.tsx` |
| Forms | **react-hook-form + zod** | Upload form validation matching the server | `pages/AdminDocuments.tsx` |
| Icons | **lucide-react** | — | everywhere |
| Tests | **vitest** (2 smoke tests only) | UI depth is browser-verified, not unit-tested | `web/src/**/*.test.ts` |

## Infrastructure

| Need | Tool | Why |
|---|---|---|
| DB | `pgvector/pgvector:pg16` | Extension preinstalled; Postgres 16 exactly |
| Orchestration | `docker compose` v2 | One command, healthcheck ordering |
| Web server | `nginx:alpine` | Serves the Vite build, proxies `/api` |
| CI | GitHub Actions | `make lint && make test` with `LLM_PROVIDER=mock` |
| Eval | plain Python + `tabulate` | Writes `eval/results/latest.md` |

## Explicitly rejected

| Rejected | Why |
|---|---|
| LangChain / LlamaIndex | Hides exactly the retrieval logic being graded; a panel cannot see what you built |
| Celery + Redis | Two more services for a queue Postgres already does transactionally |
| Pinecone / Qdrant / Weaviate | Breaks the "one SQL query carries the ACL" requirement; external network dependency |
| OpenAI embeddings | Costs money per re-index; violates "no API cost for embeddings" |
| `pdf-parse` / `PyPDF2` | No bbox ⇒ no highlight; no table API |
| Next.js | SSR is irrelevant for an authenticated SPA and complicates the compose topology |
| Tailwind UI / shadcn copy-paste | Fine, but adds a dependency surface for a graded prototype; hand-rolled components are auditable |
