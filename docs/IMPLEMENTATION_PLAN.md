# Implementation plan, gates and risks

## Gates

Every phase ends with a **gate**: a command that must exit 0 and a thing the
human must be able to *see*. If a gate fails, the phase is not done.

```bash
make up      # docker compose up -d --build, waits for healthy
make test    # pytest + vitest, exit code is the gate
make eval    # writes eval/results/latest.md
make lint    # ruff + mypy + eslint
```

| Gate | Command proving it |
|---|---|
| G0 Documents | this file + 4 docs exist; plan reviewed |
| G1 Skeleton | `make up` → `curl localhost:8000/health` = 200, `/health/db` = 200, migrations applied, login works |
| G2 Corpus | `make seed` → 26 PDFs on disk, 4 users, `psql` count matches DATA_MODEL §5 |
| G3 Ingestion | `make ingest` → every version `ready`; `make test -k ingestion` green |
| G4 Retrieval | `make test -k retrieval` green; ACL test proves zero leakage |
| G5 Answers | `make test -k chat` green with MOCK; SSE curl shows statement events |
| G6 UI | browser: login → ask → citation chip → PDF page + highlight; admin screens |
| G7 Variant A + eval | `make test -k variant_a` green; `make eval` prints a table |
| G8 Hardening | panel scenario test green; OWASP checklist signed; all docs present |

## Phase detail

### Phase 1 — Skeleton (½ day)
1. `git init`; tree exactly as REPO STRUCTURE.
2. `pyproject.toml` with pinned deps; `requirements.txt` generated from it.
3. `core/config.py` (pydantic-settings, every var in `.env.example`).
4. `main.py` + `/health`, `/health/db`; global `{code,message,details}` handler.
5. `docker-compose.yml`: `db` (pgvector/pg16), `api`, `worker`, `web`;
   healthchecks + `depends_on: condition: service_healthy`; `postgres/init/`
   creates the extension.
6. Alembic 0001–0003.
7. `core/clock.py`, `core/security.py`, `/auth/login`, `/auth/me`.
**Gate G1.** Risk retired: extension/permissions ordering.

### Phase 2 — Corpus + users (1 day)
1. `seed/generate.py`: reportlab; 26 PDFs; deterministic (fixed `random.seed`).
   Contract (clauses 4.12.3, 13.3, 20.1), Specification (layers Embankment,
   Subgrade, GSB, WMM, DBM, BC), Quality Manual (**tables**: test frequency and
   acceptance limits per layer), 6 circulars each amending a named clause from
   a date, 8 minute sets (2 tagged `PKG-2`), 2 scanned image pages, 1 conflict
   pair (two minutes, equal authority, contradictory), 1 corrected doc (v2).
2. `seed/seed.py`: users, packages, documents, versions, **amendments rows**,
   uploads via the API job queue.
3. `eval/questions.json`: 26 questions (see R9 coverage matrix).
**Gate G2.** Risk retired: PDF generation determinism, page numbering truth.

### Phase 3 — Ingestion (1.5 days)
`extract.py` (text+page+bbox), `tables.py` (find_tables → one chunk),
`ocr.py` (fallback), `chunk.py` (clause-aware), `embed.py` (batched),
`indexer.py` (single txn, uuid5 ids, idempotent), `queue.py` (SKIP LOCKED,
backoff, reason strings). Tests: table intactness, page numbers, clause
detection, OCR chunk_type, idempotent re-run, failure reason text.
**Gate G3.**

### Phase 4 — Retrieval (2 days, tests first)
Write failing tests for: ACL predicate on both arms; exact clause lookup;
RRF ordering; amendment in-force/not-yet-in-force/chain; replace-document
(nothing from old version); as-on gating. Then implement `access.py`,
`exact.py`, `hybrid.py`, `rrf.py`, `amendments.py`, `pipeline.py`.
**Gate G4.** This is the highest-risk phase; keep it pure-SQL and testable
without a server.

### Phase 5 — Answers (1.5 days)
`llm/base.py` protocol, `mock.py` (deterministic: answers by returning the
highest-scoring chunk's text with its id), `gemini.py` (REST + JSON-Lines +
429 backoff), `ollama.py`. `citations.py` validator. `services/answer.py`
orchestrates retrieve → gate → generate → validate → stream. SSE route.
Follow-up rewrite via MOCK-safe heuristic (last question + new entity) and an
LLM variant. Tests assert: fabricated chunk_id stripped; zero-citation
statement stripped; not-found exact string.
**Gate G5.**

### Phase 6 — UI (2 days)
Login → Chat (stream, citation chips, PDF pane with highlight, as-on picker,
thumbs, amendment banner, not-found with closest passages) → Admin Documents
(upload, badges with reason, replace, history) → Admin Feedback (filters).
Every list has loading/empty/error states.
**Gate G6.** Browser verification with screenshots attached as artifacts.

### Phase 7 — Variant A + eval (1 day)
`domain/variants/variant_a.py`: `detect_clause`, `exact_lookup`,
`verbatim_answer`, `should_override_vector_rank`. Tests: "What does clause
13.3 say?" returns word-for-word even when a decoy chunk outranks it; ranges
("13.3 to 13.6"); normalisation ("Clause 13.3.", "cl. 13.3"); miss falls
through to hybrid. `eval/run_eval.py` → `latest.md`.
**Gate G7.**

### Phase 8 — Hardening + docs (1 day)
Panel scenario test; OWASP Top 10 table with evidence; DEMO_SCRIPT,
SLIDES_OUTLINE, LIVE_CHANGE_PLAYBOOK; final `make up && make test && make eval`.
**Gate G8.**

## Risk register

| # | Risk | Likelihood | Impact | Mitigation (already decided) |
|---|---|---|---|---|
| R1 | pgvector extension not created because migrations run as non-superuser | High | Blocks everything | `postgres/init/00_extensions.sql` runs at initdb; migration asserts and prints the fix |
| R2 | `sentence-transformers` image is ~2.5 GB and slow to build | High | Demo friction | Multi-stage build; model baked in; `EMBEDDING_BACKEND=hash` fallback for `make test` only |
| R3 | Embedding model download at runtime makes `compose up` need network | Medium | "No manual steps" fails | Download at image build into `/models`, `HF_HUB_OFFLINE=1` at runtime |
| R4 | OCR of scanned pages mis-reads a number, breaking the eval question | Medium | One eval item fails | Scanned pages are rendered from a text source at 300 dpi with a known large font; eval asserts on a distinctive phrase, not a fragile number |
| R5 | RRF threshold mis-calibration → either no answers or garbage answers | High | Demo looks broken | Cosine gate + `not_found` flag; threshold calibrated on eval and recorded |
| R6 | LLM JSON schema drift (Gemini returns prose) | High | Answers fail validation | Strict grammar + one repair attempt + MOCK fallback with `degraded=true` |
| R7 | Streaming + validation race leaks an unvalidated statement | Medium | Fails R4 grade | Statement-level streaming only, never token-level |
| R8 | Restricted content leaking via timing or error text | Medium | Fails R7 grade | 404 everywhere, padded latency, identical body shapes, test asserts byte-identical responses for "denied" vs "never existed" |
| R9 | Replace-document leaves stale active chunks | Medium | Fails R3 grade | One transaction + DB trigger + unique partial index + test |
| R10 | pdf.js highlight drift on rotated pages | Low | Cosmetic but visible | bbox stored with rotation; text-search fallback |
| R11 | Panel live change to variant A breaks something else | Medium | Demo risk | Variant module has no imports from services; a single function is the seam; LIVE_CHANGE_PLAYBOOK lists 5 rehearsed changes |
| R12 | Windows/Docker Desktop path (OneDrive) breaking volume mounts | Medium | Setup pain | Repo cloned outside OneDrive for the demo; compose uses named volumes only, never bind-mounts of the corpus |
| R13 | Gemini free-tier 429 during eval | High | Eval numbers missing | Backoff + degraded flag; eval refuses to report if >10% degraded; MOCK numbers reported separately and labelled |
| R14 | Test suite slow (DB migrations per session) | Medium | Iteration friction | Single container, per-session schema, migration applied once, `pytest -x -q` |
| R15 | Scope creep on variants C/D | High | Mine is unfinished | B/C/D are interface-only; `VARIANT=B` returns 501 |

## Definition of done (checklist)

- [ ] `git clone && cp .env.example .env && docker compose up` → working app, seeded.
- [ ] `make test` green on a clean clone with no `LLM_API_KEY`.
- [ ] `make eval` writes `eval/results/latest.md` with 4 numbers and a table.
- [ ] Panel scenario passes as a test **and** is rehearsed in the UI.
- [ ] Variant A demonstrated: verbatim clause, decoy ranked higher, still exact.
- [ ] Zero leakage test: engineer1 asking a PKG-2 minutes question gets the R5 string.
- [ ] Replace demo: changed sentence returns new text, zero old chunks.
- [ ] All 5 required docs + README exist and are accurate.
- [ ] No `TODO`, no dead code, no commented-out blocks, `make lint` clean.
