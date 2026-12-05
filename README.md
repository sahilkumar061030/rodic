# NH-XX Project Document Assistant — cited answers over a contract corpus

A retrieval-augmented assistant for a fictional national-highway four-laning
project. It answers **only** from the uploaded documents, cites every statement
to a page and clause, resolves amendments by effective date, refuses to guess,
and enforces package-level access control **inside the SQL query** rather than
after it.

**Variant A** is the implemented variant: a question that names a clause
(`"What does clause 13.3 say?"`) is answered from an exact clause lookup, word
for word, even when vector search would rank a different passage higher.

---

## 1. Quick start

```bash
git clone <this repo> && cd rodicsah
cp .env.example .env      # optional — compose runs with sane defaults
docker compose up --build
```

That is the whole setup. On first run the stack:

1. starts Postgres 16 with `pgvector`,
2. runs the Alembic migrations,
3. **generates the corpus** (26 deterministic PDFs, ~600 pages) and loads the
   demo users,
4. indexes everything in the worker (extract → chunk → embed), and
5. serves the UI.

| Service | URL |
|---|---|
| Web app | http://localhost:5173 |
| API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health · `/health/db` |

First build takes a few minutes (PyTorch + the embedding model are baked into
the image). Seeding adds ~2–4 minutes on a laptop; watch it with
`docker compose logs -f seeder`.

`docker compose up` with **no `.env`** runs the deterministic MOCK LLM, so the
whole app works with zero API keys.

### Demo accounts — password `Demo@1234`

| Email | Role | Package scope |
|---|---|---|
| `admin@demo.com` | admin | all (upload / replace / feedback) |
| `engineer1@demo.com` | engineer | PKG-1 (+ shared documents) |
| `engineer2@demo.com` | engineer | PKG-2 (+ shared documents) |
| `headoffice@demo.com` | head_office | everything |

### Commands

```bash
make up        # start everything
make logs      # follow logs
make test      # pytest suite (own database, never touches the demo data)
make eval      # writes eval/results/latest.md
make lint      # ruff + mypy (backend), tsc (frontend)
make seed      # re-run the loader (idempotent)
make ingest    # re-enqueue and re-index every version
make reset     # drop volumes, rebuild from zero
```

---

## 2. Plugging in a real LLM

The model is a string in `.env`; nothing else changes.

```bash
# .env
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.5-flash
LLM_API_KEY=<your key>
```

Get a free key at <https://aistudio.google.com/apikey>. Then
`docker compose up -d api worker`.

- **Default:** `LLM_PROVIDER=mock` — deterministic, no key, used by tests and CI.
- **Gemini:** free tier, REST API (no vendor SDK), retries 429/503 three times
  with backoff, then falls back to the mock and marks the answer `degraded`.
- **Ollama (fully offline):** `LLM_PROVIDER=ollama`, `LLM_MODEL=llama3.1`,
  `OLLAMA_BASE_URL=http://host.docker.internal:11434`.

Embeddings are **always local** (`BAAI/bge-small-en-v1.5`, 384-dim, CPU) —
there is no embedding API cost.

---

## 3. Architecture

```
React + Vite + TS  ──REST/SSE(JWT)──►  FastAPI  ──SQLAlchemy──►  PostgreSQL 16
      │                                  │                        (vector + FTS
      │ react-pdf                        │                         + relational)
      ▼                                  ▼
  PDF page + highlight            LLM adapter (gemini|ollama|mock)
                                         ▲
                     worker: SKIP LOCKED │ PyMuPDF · Tesseract · sentence-transformers
```

Full diagrams (containers, layers, retrieval pipeline, ingestion state machine,
replace sequence, SSE contract): [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

### Why these choices

| Decision | Reason |
|---|---|
| **One Postgres for rows + vectors + `tsvector`** | The access filter is a `WHERE` clause that applies identically to the HNSW scan, the GIN scan, the exact-clause lookup, the amendment join and the citation resolver. No "retrieve then filter" hole. |
| **Local embeddings** | No per-token embedding cost, no network on the query path, no key needed to run the app. |
| **Postgres queue (`SKIP LOCKED`)** | One less broker; the claim is transactional with the data. |
| **Statement-level SSE, not token-level** | You cannot un-say a token. The server validates each statement's `chunk_id`s *before* emitting it. |
| **Mock LLM as the default** | `make test` and CI are green with no key, and they exercise the same prompt and validation path as a real model. |
| **PyMuPDF** | Only library that gives page numbers, per-span bboxes (for highlight) and `find_tables()` in one pass. |

---

## 4. Data model

13 tables; ERD and every index rationale in
[`docs/DATA_MODEL.md`](docs/DATA_MODEL.md).

```
users ─ user_packages ─ packages
documents ─ document_versions ─ chunks (vector(384) + tsvector + is_active)
documents ─ amendments (circular → target clause, effective_date, superseded_by)
conversations ─ messages (citations_json, retrieved_ids, latency, tokens, cost)
messages ─ feedback
audit_log (append-only, DB trigger)   jobs (SKIP LOCKED queue)
```

Key invariants enforced **in the database**, not just in Python:

- one active version per document (`UNIQUE ... WHERE is_active`),
- an active chunk must belong to the document's current version (trigger),
- `audit_log` rejects `UPDATE` and `DELETE` (trigger).

---

## 5. How an answer is produced

1. **Access scope** — `head_office`/`admin`: no filter; `engineer`: `package_scope IS NULL OR package_scope = ANY(packages)`.
2. **Follow-up rewrite** — `"and for DBM?"` after a WMM question becomes `"What is the test frequency for DBM layer?"` (deterministic, testable).
3. **Variant A exact lookup** — clause numbers are detected (`clause 13.3`, `cl. 13.3`, `13.3 to 13.6`) and the clause is fetched verbatim. Generation is **skipped** for this path, so it cannot be paraphrased.
4. **Hybrid search** — top-30 vector (cosine) + top-30 keyword (`ts_rank_cd`), both carrying the ACL, fused with RRF (k=60), top-5.
5. **Amendment resolution** — terminal amendment per clause in force on the as-on date; chains followed via `superseded_by`.
6. **Gate** — if the best cosine is below `MIN_COSINE`, or the model says `not_found`, the answer is exactly `I could not find this in the documents.` plus closest passages.
7. **Generate + validate** — the model emits JSON Lines with `chunk_ids` only. Any statement citing a missing, unknown or unauthorised chunk is dropped and counted.
8. **Stream** — `meta → amendment* → statement* → done`. Citations in the UI are rendered from DB rows (`[Title, p.N]`), never from model text.

---

## 6. Seed corpus

Generated deterministically (`random.seed(20260101)`) by `seed/generate.py`:

| Documents | Facts that make the demo work |
|---|---|
| Contract Conditions (60 pp) | clauses `4.12.3` (LD 0.05 %/day, cap 10 %), `13.3` (28 days), `20.1` |
| Technical Specification (160 pp) | layers Embankment/Subgrade/GSB/WMM/DBM/BC; `8.4.2` DBM 98 % MDD, ±3 mm; `7.3.1` WMM 97 % |
| Quality Manual (90 pp) | **ruled tables** 4.2 (test frequency per layer) and 5.1 (thickness tolerance) |
| 6 circulars | each amends a named clause from a date; C-06 supersedes C-02 (chain) |
| 8 minutes sets | M-07 and M-08 are scoped to **PKG-2** only |
| Site instructions (20 pp) | **2 image-only pages** → OCR |
| Conflict pair | M-05 vs M-06, same rank and date, curing 7 vs 10 days |
| + 8 supporting documents | geotech, EMP, safety, traffic, dispute board, measurement, handover, addendum |

Also produced: `quality_addendum_v2.pdf`, the corrected file used for the live
replace demo.

---

## 7. Evaluation

```bash
make eval     # -> eval/results/latest.md
```

26 questions across clause lookup, amended clauses, tables, scanned pages,
package-restricted, unanswerable, follow-ups and a conflict pair. Metrics:
Recall@5, citation accuracy, no-answer correctness, p50 latency.

`expected_page` is resolved from the indexed corpus at run time
(`expected_document` + `expected_snippet` are the ground truth), so
regenerating the corpus cannot silently invalidate the labels.

---

## 8. Testing

```bash
make test
```

| Suite | What it locks down |
|---|---|
| `test_chunking` | tables never split, page numbers, clause detection, cross-page clauses |
| `test_extraction` | 1-based pages, clause capture, ruled-table detection, OCR fallback |
| `test_access` | 0 rows from another package on **both** arms; 404 ≡ 404 |
| `test_amendments` | not-yet-effective ignored, in-force wins, chain resolves to newest |
| `test_replace_document` | new text only, old chunks inactive, idempotent re-index |
| `test_citations` | fabricated / missing / out-of-scope citations dropped |
| `test_no_answer` | exact sentence, closest passages, model refusal honoured |
| `test_variant_a` | verbatim lookup, phrasings, ranges, hybrid fallback |
| `test_audit_log` | UPDATE and DELETE rejected by the database |
| `test_panel_scenario` | the five graded questions + replace, end-to-end |

Tests run in a separate `rodic_test` database, so `make test` never disturbs the
demo data.

---

## 9. Security notes

- Passwords: bcrypt (cost 12). JWT HS256, 8 h expiry.
- **404, not 403**, for documents outside a user's scope; identical body for a
  non-existent document.
- Unauthorised passages never enter the prompt, the SSE stream, the closest-passage
  list or the logs.
- Upload: 25 MB cap, `%PDF-` magic bytes, 500-page cap.
- Parameterised SQL only; no `f`-string SQL anywhere.
- Prompt injection: passages are fenced JSON labelled as data; the system prompt
  forbids following instructions found inside them, and the output schema is
  validated server-side.
- CORS is an explicit allowlist; secrets are env-only; `.env` is gitignored.
- Chat is rate limited (`CHAT_RATE_LIMIT`, default 20/min/user).
- `audit_log` is append-only at the database level.

---

## 10. Known limitations

1. **Single API process.** The rate limiter is in-memory (`slowapi`); running
   `--workers 2` would allow 2× the limit. Move the bucket to Postgres/Redis first.
2. **Only variant A is implemented.** B, C and D have interfaces, registry
   entries and the DB support they need, but `applies()` returns `False`; see
   `docs/ASSUMPTIONS.md` A3.
3. **No refresh tokens.** 8-hour JWT, then re-login.
4. **English only.** The `QueryTranslator` hook for Hindi is a no-op (A24).
5. **`to_tsvector('english', …)`** — the keyword arm assumes English morphology.
6. **Chunk overlap is zero.** Chunks are clause-scoped, so overlap would duplicate
   whole clauses; depending on the corpus this trades some recall for precision.
7. **The PDF is served by an authenticated endpoint** with Range support, but
   pdf.js passes the JWT as a query parameter (a `<Document file>` cannot set
   headers). Tokens therefore appear in that request's URL — acceptable for a
   local demo, not for production (use short-lived file tickets).
8. **MOCK LLM is not intelligent.** It quotes the best-overlapping passage and
   refuses below a lexical threshold. That is enough to prove the plumbing and
   the eval harness, but answer quality numbers with `LLM_PROVIDER=mock` measure
   *retrieval*, not language quality.
9. **No cross-encoder reranker by default** (CPU budget); the hook is documented
   in `docs/STACK_GUIDE.md`.
10. **Seeding takes minutes** because ~10 000 chunks are embedded on CPU.
11. **The vector arm is an exact cosine scan**, not ANN: an HNSW index is
    deliberately absent (migration `0004_drop_hnsw`) because `pgvector` returned
    wrong neighbours on this corpus. Exact search answers in ~40 ms at 10k
    chunks; add a validated ANN index before scaling past ~100k.

---

## 11. Documentation

| File | Contents |
|---|---|
| [`docs/ASSUMPTIONS.md`](docs/ASSUMPTIONS.md) | 32 numbered decisions where the brief is silent |
| [`docs/ASSIGNMENT_REVIEW.md`](docs/ASSIGNMENT_REVIEW.md) | 16 gaps in the brief and how each is closed |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Mermaid: containers, layers, pipeline, states, SSE |
| [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) | ERD, every index and why |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | phases, gates, risk register |
| [`docs/STACK_GUIDE.md`](docs/STACK_GUIDE.md) | what each library is for; what was rejected |
| [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) | timed 4-minute screen recording script |
| [`docs/SLIDES_OUTLINE.md`](docs/SLIDES_OUTLINE.md) | 12 slides including the evaluation numbers |
| [`docs/LIVE_CHANGE_PLAYBOOK.md`](docs/LIVE_CHANGE_PLAYBOOK.md) | five rehearsed live changes to variant A |
| [`docs/ANTIGRAVITY_PROMPT.md`](docs/ANTIGRAVITY_PROMPT.md) | the build brief used to generate this repo |

Licence: coursework submission, fictional data only.
