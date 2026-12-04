# Antigravity master prompt

Paste **everything below the `---` line** into Antigravity as a single message
(or as the project brief). It is written to be executed stage by stage with
hard gates, so the agent cannot "finish" with a broken repo.

Two companion files go with it and must be pasted into the repo first:

- `docs/ASSUMPTIONS.md` (decisions already made — do not re-litigate)
- `docs/DATA_MODEL.md` (schema of record)

If you are running this against MY build instead, just say "continue from
Phase 1" — the Phase 0 docs already exist.

---

# ROLE

You are a senior full-stack + applied-ML engineer shipping a graded university
project: **"Project document assistant with cited answers (RAG)"**. You write
production-quality code, you write tests before implementations where the brief
says so, and you never leave a placeholder.

You work in **stages with hard gates**. A stage is finished only when its gate
command exits 0 **and** its observable behaviour has been verified. If a gate
fails, you fix it before starting the next stage. Never report a stage as
complete because files were written.

# 0. NON-NEGOTIABLE OUTCOME

After `git clone`, `cp .env.example .env`, `docker compose up --build`, a
reviewer can: log in as four different seeded users, ask a question, see a
streaming cited answer, click a citation and land on the right PDF page with the
passage highlighted, upload and index a new PDF, replace a document with a
corrected version and see only the new text, and rate an answer. No manual
migration, seeding, or key entry is required.

# 1. HARD CONSTRAINTS (violating any of these fails the project)

1. **Variant A is the implemented variant.** A question naming a clause
   (`"What does clause 13.3 say?"`) must return that clause **word for word**
   from an exact `clause_no` lookup, even when vector search ranks a different
   chunk higher. Variants B, C, D get an interface + registry entry only.
2. **Access control is a SQL predicate**, reused by the vector arm, the keyword
   arm, the exact-clause lookup, the amendment lookup, the citation resolver and
   the PDF file route. Never retrieve first and filter in Python.
3. **The model never writes a citation.** It emits `chunk_ids` only. Titles,
   page numbers, clause numbers and excerpts are rendered from the database.
4. **Every statement must carry at least one `chunk_id` that is in the
   authorised retrieved set**, or the statement is dropped and counted.
5. **Unauthorised documents are indistinguishable from non-existent ones.**
   HTTP 404 with the identical body shape, padded latency, no hints in the
   closest-passages list, no hints in logs returned to the client.
6. **No answer** returns exactly `I could not find this in the documents.`
   plus the closest passages with citations.
7. **Embeddings are local** (sentence-transformers). Only the chat LLM may use
   an API key.
8. **All "now" flows through an injectable `Clock`.** No `datetime.now()` outside
   `core/clock.py`.
9. **No `TODO`, no `pass  # implement later`, no dead code, no commented-out
   blocks.** If something is out of scope, do not create the file.
10. **`make test` must be green with no `LLM_API_KEY` present.** The MOCK
    provider is the default in `docker-compose.yml` and CI.

# 2. PINS

Python 3.11 · FastAPI 0.115 · SQLAlchemy 2.0 (async, asyncpg) · Alembic 1.13 ·
pydantic 2.9 · pgvector 0.7 · PostgreSQL 16 (`pgvector/pgvector:pg16`) ·
PyMuPDF 1.24 · pytesseract 0.3.13 + tesseract-ocr · sentence-transformers 3.2
(`BAAI/bge-small-en-v1.5`, 384 dims) · httpx 0.27 · slowapi 0.1.9 ·
passlib[bcrypt] 1.7 · python-jose 3.3 · structlog 24 · pytest 8 +
pytest-asyncio 0.24 · Node 20 · Vite 5 · React 18 · TypeScript 5.6 ·
Tailwind 3.4 · @tanstack/react-query 5 · react-pdf 9 · lucide-react ·
vitest 2 · nginx:alpine.

Do not upgrade or add anything else without writing one sentence in
`docs/ASSUMPTIONS.md` explaining why.

# 3. EXACT FILE TREE

Create exactly this. Any file not listed must not exist.

    rodicsah/
      docker-compose.yml
      Makefile
      README.md
      .env.example
      .gitignore
      .github/workflows/ci.yml
      docker/postgres/init/00_extensions.sql
      docker/nginx/default.conf
      backend/
        Dockerfile
        pyproject.toml
        requirements.txt
        alembic.ini
        alembic/env.py
        alembic/versions/0001_initial.py
        alembic/versions/0002_indexes.py
        alembic/versions/0003_triggers.py
        app/__init__.py
        app/main.py
        app/core/config.py
        app/core/clock.py
        app/core/db.py
        app/core/security.py
        app/core/errors.py
        app/core/logging.py
        app/core/ratelimit.py
        app/models/__init__.py
        app/models/base.py
        app/models/user.py
        app/models/document.py
        app/models/chunk.py
        app/models/amendment.py
        app/models/conversation.py
        app/models/job.py
        app/models/audit.py
        app/schemas/auth.py
        app/schemas/document.py
        app/schemas/chat.py
        app/schemas/feedback.py
        app/schemas/common.py
        app/domain/access.py
        app/domain/effective.py
        app/domain/amendments.py
        app/domain/authority.py
        app/domain/text.py
        app/domain/variants/__init__.py
        app/domain/variants/base.py
        app/domain/variants/registry.py
        app/domain/variants/variant_a.py
        app/domain/variants/variant_b_stub.py
        app/domain/variants/variant_c_stub.py
        app/domain/variants/variant_d_stub.py
        app/retrieval/context.py
        app/retrieval/query_rewrite.py
        app/retrieval/exact.py
        app/retrieval/hybrid.py
        app/retrieval/rrf.py
        app/retrieval/amendments.py
        app/retrieval/pipeline.py
        app/ingestion/extract.py
        app/ingestion/tables.py
        app/ingestion/ocr.py
        app/ingestion/chunk.py
        app/ingestion/embed.py
        app/ingestion/indexer.py
        app/ingestion/queue.py
        app/llm/base.py
        app/llm/mock.py
        app/llm/gemini.py
        app/llm/ollama.py
        app/llm/factory.py
        app/llm/pricing.py
        app/services/auth_service.py
        app/services/document_service.py
        app/services/chat_service.py
        app/services/citations.py
        app/services/feedback_service.py
        app/services/audit_service.py
        app/api/deps.py
        app/api/routes/health.py
        app/api/routes/auth.py
        app/api/routes/documents.py
        app/api/routes/chat.py
        app/api/routes/feedback.py
        app/api/routes/admin.py
        tests/conftest.py
        tests/factories.py
        tests/test_health.py
        tests/test_auth.py
        tests/test_chunking.py
        tests/test_extraction.py
        tests/test_access.py
        tests/test_replace_document.py
        tests/test_amendments.py
        tests/test_citations.py
        tests/test_no_answer.py
        tests/test_variant_a.py
        tests/test_panel_scenario.py
        tests/test_audit_log.py
      worker/
        Dockerfile
        main.py
      seed/
        generate.py
        seed.py
        users.json
        corpus_spec.py
      eval/
        questions.json
        run_eval.py
        results/.gitkeep
      web/
        Dockerfile
        package.json
        vite.config.ts
        tsconfig.json
        tailwind.config.js
        postcss.config.js
        index.html
        nginx.conf
        src/main.tsx
        src/App.tsx
        src/index.css
        src/api/client.ts
        src/api/sse.ts
        src/api/queries.ts
        src/hooks/useAuth.ts
        src/hooks/useChatStream.ts
        src/pages/Login.tsx
        src/pages/Chat.tsx
        src/pages/AdminDocuments.tsx
        src/pages/AdminFeedback.tsx
        src/components/CitationChip.tsx
        src/components/PdfViewer.tsx
        src/components/AnswerCard.tsx
        src/components/ClosestPassages.tsx
        src/components/StatusBadge.tsx
        src/components/AsOnPicker.tsx
        src/components/AmendmentBanner.tsx
        src/components/FeedbackButtons.tsx
        src/components/EmptyState.tsx
        src/components/ErrorState.tsx
        src/components/Spinner.tsx
      docs/
        ASSUMPTIONS.md
        ARCHITECTURE.md
        DATA_MODEL.md
        DEMO_SCRIPT.md
        SLIDES_OUTLINE.md
        LIVE_CHANGE_PLAYBOOK.md

# 4. MODULE CONTRACTS

Implement these signatures **exactly**; they are what makes the stages fit
together. Type-check everything.

    # core/clock.py
    class Clock(Protocol):
        def now(self) -> datetime: ...
        def today(self) -> date: ...
    class SystemClock(Clock): ...
    class FixedClock(Clock):
        def __init__(self, instant: datetime) -> None: ...

    # core/db.py
    engine: AsyncEngine
    SessionLocal: async_sessionmaker[AsyncSession]
    async def get_session() -> AsyncIterator[AsyncSession]: ...

    # domain/access.py
    @dataclass(frozen=True)
    class AccessScope:
        user_id: UUID
        role: Role
        package_ids: frozenset[UUID]
        def is_unrestricted(self) -> bool: ...
    def scope_for(user: User) -> AccessScope: ...
    def chunk_predicate(scope: AccessScope) -> ColumnElement[bool]:
        """chunks.package_scope IS NULL OR chunks.package_scope = ANY(scope.package_ids)
        (True for head_office/admin). Used verbatim in every retrieval query."""

    # domain/effective.py
    def in_force(effective: date | None, as_on: date) -> bool: ...
    def as_on_or_today(as_on: date | None, clock: Clock) -> date: ...

    # domain/variants/base.py
    class Variant(Protocol):
        code: str                      # "A"
        def applies(self, query: str) -> bool: ...
        async def candidates(self, session, ctx: RetrievalContext) -> list[ScoredChunk]: ...
        def finalize(self, query: str, picked: list[ScoredChunk]) -> list[ScoredChunk]: ...

    # retrieval/context.py
    @dataclass(frozen=True)
    class RetrievalContext:
        query: str
        scope: AccessScope
        as_on: date
        top_k: int
        min_cosine: float

    @dataclass
    class ScoredChunk:
        chunk_id: UUID
        document_id: UUID
        title: str
        doc_type: str
        page_start: int
        page_end: int
        clause_no: str | None
        chunk_type: str
        content: str
        table_json: dict | None
        bbox_json: dict | None
        vector_score: float | None
        keyword_score: float | None
        fused_score: float | None
        source: str                    # "vector" | "keyword" | "both" | "exact"

    # retrieval/pipeline.py
    @dataclass
    class RetrievalResult:
        chunks: list[ScoredChunk]
        allowed_ids: frozenset[UUID]
        best_cosine: float
        below_threshold: bool
        amendments: list[AmendmentResolution]
        exact_hit: bool

    async def retrieve(session, ctx: RetrievalContext,
                       variant: Variant) -> RetrievalResult: ...

    # retrieval/rrf.py
    def rrf(rank_lists: list[list[UUID]], k: int = 60) -> dict[UUID, float]: ...

    # retrieval/amendments.py
    @dataclass
    class AmendmentResolution:
        target_clause_no: str
        change_type: str
        circular_id: UUID
        circular_title: str
        circular_chunk_id: UUID
        effective_date: date
        old_text: str
        new_text: str
        chain: list[UUID]
        summary: str

    async def resolve_for_chunks(session, chunks: list[ScoredChunk],
                                 scope: AccessScope, as_on: date
                                 ) -> list[AmendmentResolution]: ...

    # llm/base.py
    class LLMProvider(Protocol):
        name: str
        async def stream_answer(self, system: str, user: str,
                                model: str) -> AsyncIterator[str]:
            """Yields JSON-Lines: {"op":"statement",...} / {"op":"done",...}"""
        async def complete_json(self, system: str, user: str, model: str) -> str: ...

    # services/citations.py
    @dataclass
    class ValidatedStatement:
        text: str
        citations: list[Citation]
    @dataclass
    class Citation:
        chunk_id: UUID
        document_id: UUID
        title: str
        page: int
        clause_no: str | None
        excerpt: str
        bbox: dict | None
    def validate(statements: Iterable[dict], allowed: dict[UUID, ScoredChunk]
                 ) -> tuple[list[ValidatedStatement], int]:
        """Returns (kept, dropped_count). Drops any statement with a missing,
        unknown, or unauthorised chunk_id. Never mutates the model's text."""

    # services/chat_service.py
    async def answer_stream(session, user, request: ChatRequest,
                            clock: Clock) -> AsyncIterator[SSEEvent]: ...

# 5. STAGES AND GATES

### Stage 1 — Skeleton
Build: compose (db/api/worker/web with healthchecks and `service_healthy`
ordering), config, logging, errors, db, clock, security, models, migrations
0001–0003, `/health`, `/health/db`, `/auth/login`, `/auth/me`, Makefile targets
`up down logs test lint fmt seed ingest eval`.
**Gate:**
    docker compose up -d --build
    curl -sf localhost:8000/health && curl -sf localhost:8000/health/db
    make lint
`GET /health/db` must report `{"db":"ok","vectors":"ok","fts":"ok"}` and must
actually run `SELECT 1` plus `SELECT '[1,2,3]'::vector` and a `to_tsvector`
round-trip. Do not return a static `{"status":"ok"}`.

### Stage 2 — Seed corpus
Build `seed/` to produce exactly 26 PDFs in `seed/out/` deterministically
(fixed `random.seed(20260101)`), and to load them through the API's job queue.

Corpus spec (`seed/corpus_spec.py` must be the single source of truth, imported
by both the generator and the tests):

- **Contract Conditions** (42 pp): clauses `1.1`…`20.4` including
  `4.12.3` (liquidated damages 0.05 % per day, cap 10 %),
  `13.3` (Engineer's decision within 28 days),
  `20.1` (dispute notice within 28 days of the decision).
- **Technical Specification** (120 pp): clause groups per layer —
  Embankment `4.x`, Subgrade `5.x`, GSB `6.x`, WMM `7.x`, DBM `8.x`, BC `9.x`.
  Each layer clause set: thickness, compaction (% MDD), tolerance (mm).
  Key fact: `8.4.2` DBM compaction = **98 % MDD**, tolerance ±3 mm.
- **Quality Manual** (60 pp) **with real tables**: Table 4.2 "Test frequency
  per layer" (columns: Layer | Test | Frequency | Acceptance) where
  WMM = 1 test / 250 m³ and DBM = 1 test / 100 m³; Table 5.1 "Acceptance
  limits".
- **6 Circulars**, each amending a *named clause* of a named document with an
  `effective_date`, and each writing an `amendments` row:
  C-01/2025 → Spec `8.4.2` DBM compaction 98 % → **97 %**, effective 2025-06-01.
  C-02/2025 → Contract `4.12.3` LD rate 0.05 % → 0.075 %, effective 2025-07-15.
  C-03/2025 → Quality Manual Table 4.2 DBM frequency 1/100 m³ → 1/150 m³.
  C-04/2025 → Contract `13.3` decision period 28 → 21 days.
  C-05/2025 → Spec `7.3.1` WMM compaction 97 % → 98 %.
  C-06/2025 → **amends C-02/2025** (chain): LD cap 10 % → 8 %, effective
  2025-11-01, with `superseded_by` set on C-02's amendment row.
- **8 minutes sets**: 6 global, 2 tagged `PKG-2` containing an exclusive fact
  ("joint spacing for Package 2 fixed at 3.0 m") that must never reach a
  PKG-1 engineer.
- **2 scanned pages** (rendered to image, no text layer) containing
  "Trial patch shall be laid over 100 m length" — the OCR question.
- **Conflict pair for variant D**: two global minutes, same `authority`,
  same effective date, curing period 7 days vs 10 days, neither amending the
  other.
- **1 corrected document**: Quality Manual v2 fixing a typo'd acceptance value
  (`0.5 %` → `0.05 %`), used by the replace demo.

Users (`seed/users.json`, password `Demo@1234` for all):
`admin@demo.com` admin · `engineer1@demo.com` engineer PKG-1 ·
`engineer2@demo.com` engineer PKG-2 · `headoffice@demo.com` head_office.
Packages `PKG-1..PKG-4`.

**Gate:** `make seed` then
    psql -c "select count(*) from documents"   -- 26
    psql -c "select count(*) from chunks"      -- > 1800
    psql -c "select count(*) from amendments"  -- 7 rows + chain
and every `document_versions.status = 'ready'`.

### Stage 3 — Ingestion (tests first)
Write the tests, watch them fail, then implement:
`test_extraction.py` (page numbers 1-based on a 3-page fixture; OCR page has
`chunk_type='ocr'`), `test_chunking.py` (a table chunk is never split; its
`table_json.headers` match the PDF; clause numbers detected for `4.12.3`,
`13.3`, `20.1`; a clause spanning 2 pages keeps `page_start != page_end`),
plus an idempotency test (run the job twice → identical chunk ids).
**Gate:** `make test -k "chunking or extraction"`.

### Stage 4 — Retrieval (tests first)
Failing tests first: `test_access.py` (engineer1 must get 0 chunks from the
PKG-2 minutes on both arms; head_office gets them), `test_amendments.py`
(amendment before its effective date is ignored; on/after it wins; chain
C-06 → C-02 resolves to the newest), `test_replace_document.py` (after replace:
a query for the changed value returns new text and **zero** old-version chunks;
old chunks are `is_active=false`; `documents.current_version_id` is the new
version).
Then implement exact/hybrid/rrf/amendments/pipeline.
**Gate:** `make test -k "access or amendment or replace"`.

### Stage 5 — Answers
`mock.py` must be deterministic and honest: it returns the top chunk's content
as one statement citing that chunk, and `not_found` when the pipeline says
`below_threshold`. `gemini.py` uses `LLM_MODEL` and `LLM_API_KEY`, retries
429/503 3× with backoff, sets `degraded=true` on fallback.
`test_citations.py`: a statement citing a fabricated uuid is dropped and
counted; a statement with `chunk_ids: []` is dropped; a statement whose chunk
is outside the user's packages is dropped.
`test_no_answer.py`: response text is exactly
`I could not find this in the documents.` and `closest_passages` is redacted.
SSE test: events arrive in order `meta → statement* → done`.
**Gate:** `make test -k "chat or citation or no_answer"`.

### Stage 6 — UI
Screens: Login, Chat (streaming bubbles, citation chips, right-hand PDF pane,
as-on picker, amendment banner, thumbs up/down + comment, not-found card with
closest passages), Admin Documents (upload with doc-type/issue/effective/scope/
amended-clause fields, status badge with failure reason tooltip, replace button,
version history drawer), Admin Feedback (filter by rating/date/user, comment
list). Every list has loading, empty and error states.
**Gate:** drive it in the browser: log in as `engineer1@demo.com`, ask
"Minimum compaction for the DBM layer?", click the citation, confirm the PDF
opens on the cited page with the passage highlighted.

### Stage 7 — Variant A + eval
`variant_a.py` (~80 lines, no imports from `services/`):
    CLAUSE_RE = re.compile(r"\b(?:clause|cl\.?|section|para\.?)\s*(\d+(?:\.\d+)*)", re.I)
    def detect_clause(query: str) -> str | None: ...
    async def exact_lookup(session, ctx, clause_no) -> list[ScoredChunk]: ...
    def finalize(query, picked) -> list[ScoredChunk]:   # verbatim first, then the rest
    def verbatim_text(chunk: ScoredChunk) -> str: ...    # unmodified, no summarisation
Tests: decoy ranked first by vector, exact still wins; `"Clause 13.3."`;
`"cl. 13.3"`; range `"13.3 to 13.6"` returns both, in order; `"clause 99.9"`
falls through to hybrid.
`eval/questions.json`: 26 items, tags covering clause (4), amended (5),
table (4), scanned/OCR (2), package-restricted (3), unanswerable (4),
follow-up (2), conflict (2). Fields: `id, question, tag, expected_document,
expected_page, expected_clause, unanswerable, follow_up_to`.
`eval/run_eval.py` calls the service layer directly (no HTTP), computes
Recall@5, Citation accuracy, No-answer correctness, p50 latency, prints a
markdown table and writes `eval/results/latest.md`.
**Gate:** `make eval` prints the table and the four numbers.

### Stage 8 — Hardening + docs
`test_panel_scenario.py` runs the five panel questions plus the replace step
end-to-end through `ChatService`. Write the OWASP Top 10 table in README with
the file that implements each control. Write DEMO_SCRIPT.md (timed 3–5 min,
second-by-second), SLIDES_OUTLINE.md (12 slides, numbers from
`eval/results/latest.md`), LIVE_CHANGE_PLAYBOOK.md (5 rehearsed variant-A
changes with the exact diff for each), README.md (run, architecture, data model,
assumptions, model name + key, seed accounts table, known limitations).
**Gate:** `make up && make test && make lint && make eval`.

# 6. TEST MATRIX (all must exist and pass)

| Test | Asserts |
|---|---|
| `test_chunking::table_never_split` | 1 chunk for Table 4.2, `table_json.headers` correct |
| `test_chunking::page_numbers` | every chunk has `1 <= page_start <= page_end <= page_count` |
| `test_chunking::clause_detected` | `4.12.3`, `13.3`, `20.1` extracted; no false positive on `4.12.3.1` body text |
| `test_extraction::ocr_page` | scanned page → `chunk_type='ocr'`, page number correct |
| `test_access::engineer_cannot_see_other_package` | 0 rows from PKG-2 minutes, both arms |
| `test_access::head_office_sees_all` | PKG-2 minutes retrieved |
| `test_access::file_route_404` | `/documents/{pk2_id}/file` → 404 for engineer1, byte-identical to unknown id |
| `test_amendments::not_yet_effective_ignored` | as_on 2025-05-31 → original 98 % |
| `test_amendments::in_force_wins` | as_on 2025-06-15 → 97 %, cites clause + circular, states old→new |
| `test_amendments::chain` | C-06 supersedes C-02 → newest cap, chain length 2 |
| `test_replace_document::new_text_only` | 0 chunks from old version, new value retrievable |
| `test_citations::fabricated_id_dropped` | dropped count 1, answer has no such citation |
| `test_citations::uncited_statement_dropped` | `chunk_ids: []` → dropped |
| `test_citations::out_of_scope_chunk_dropped` | citation to PKG-2 chunk dropped |
| `test_no_answer::exact_string` | equals the R5 sentence character-for-character |
| `test_variant_a::verbatim_beats_vector` | decoy scores higher, exact text returned |
| `test_variant_a::variants_of_phrasing` | `Clause 13.3.`, `cl. 13.3`, range form |
| `test_audit_log::append_only` | UPDATE and DELETE on `audit_log` raise |
| `test_panel_scenario::all_five_then_replace` | the graded walkthrough |

# 7. STYLE

- Type hints everywhere; `mypy --strict` on `app/domain`, `app/retrieval`,
  `app/llm`.
- `ruff` with `E,F,I,N,UP,B,S` — no `noqa` without a one-line reason.
- Async all the way down in the API; sync only inside the worker's CPU work.
- Docstrings on every public function: one line of *why*, not *what*.
- Errors: `{code, message, details}` always, from `core/errors.py`.
- Logs: structured, no passage text at `INFO` for restricted documents.
- Commits: one per stage slice, imperative subject under 72 chars, e.g.
  `feat(retrieval): add RRF fusion over vector and keyword arms`.

# 8. WHAT NOT TO DO

- Do not add a second database, Redis, Celery, LangChain or an external vector
  store.
- Do not filter by package in Python after retrieval.
- Do not let the LLM produce titles or page numbers.
- Do not stream raw tokens of a JSON payload.
- Do not return 403 for a document the user cannot see.
- Do not write `datetime.now()` anywhere but `core/clock.py`.
- Do not skip a test to make the suite green.
- Do not create empty placeholder files to satisfy the tree.
- Do not ask me clarifying questions: decide, and append the decision to
  `docs/ASSUMPTIONS.md`.

# 9. FINAL REPORT FORMAT

When the last gate passes, reply with:

1. `docker compose up` output summary (services healthy).
2. `make test` summary line (N passed).
3. `make eval` table copied from `eval/results/latest.md`.
4. The five panel answers, quoted, with their citations.
5. Known limitations (be honest: single API worker rate limit, no refresh
   tokens, no Hindi, no reranker default).
6. A list of every file created, grouped by directory.
