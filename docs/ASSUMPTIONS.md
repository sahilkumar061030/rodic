# Assumptions

Every numbered assumption below is a decision this build makes where the brief
is silent or ambiguous. Each is implemented; none is a placeholder.

| # | Assumption | Rationale / where it lives |
|---|---|---|
| A1 | The assignment PDF at `/docs/assignment.pdf` was not present in the workspace at build start. Requirements are taken verbatim from the written brief. If the PDF differs, only the changed clause is re-derived. | Verified by `ls /docs` → not found. |
| A2 | **Variant A** is the implemented variant (question naming a clause → word-for-word answer via exact lookup even if vector search ranks it low). | The brief already mandates exact clause lookup as pipeline step 3, so A is the variant that makes the mandated pipeline coherent; it is also the smallest module to live-change. Switch with `VARIANT=A\|B\|C\|D`. |
| A3 | Variants B, C, D are *architected* (interface + registry + DB support) but not fully implemented. Their `applies()` returns `False`, so the app keeps working on hybrid retrieval, and `GET /admin/variants` reports `implemented: false` for them. | "Only fully implement mine." Interface in `domain/variants/base.py`; stubs in `variant_b_stub.py` etc. |
| A4 | All dates are calendar dates, no timezone. Business timezone `Asia/Kolkata`. `Clock` is injectable everywhere; production uses `SystemClock`. | Amendments and "as on" must be testable at a fixed instant. |
| A5 | "In force on date D" means `effective_date <= D`. Same-day amendments are in force. | Inclusive comparison, single helper `domain/effective.py::in_force()`. |
| A6 | `package_scope IS NULL` = all packages. Engineer's filter is `package_scope IS NULL OR package_scope = ANY(:user_packages)`. `head_office` and `admin` see everything. | R7. |
| A7 | Unauthorised document access returns **404** with the same body shape as "document does not exist". No 403 anywhere on document/citation routes. | R7. |
| A8 | Embeddings: `BAAI/bge-small-en-v1.5`, 384 dimensions, CPU, downloaded at image build time into `/models`. `EMBEDDING_MODEL` is env-swappable to `intfloat/multilingual-e5-small` (also 384) with no migration. | Matches `vector(384)`; no API cost; multilingual upgrade path for Hindi. |
| A9 | Default LLM is Gemini free tier, model from `LLM_MODEL` (default `gemini-2.5-flash`). `docker compose up` ships `LLM_PROVIDER=mock` so the entire app works with **zero keys**; setting `LLM_PROVIDER=gemini` + `LLM_API_KEY` in `.env` flips it. | R: "mock provider so CI runs without a key". |
| A10 | SSE event vocabulary is fixed: `meta`, `statement`, `citation`, `not_found`, `closest`, `done`, `error`. `statement` is only emitted *after* citation validation. | Resolves the stream-vs-validate tension (ASSIGNMENT_REVIEW G5). |
| A11 | Cost is estimated from a static per-1k-token table in `llm/pricing.py` and stored in micro-USD. It is telemetry, never billing. | Stretch: cost per answer. |
| A12 | Rate limit: 20 chat requests/minute/user, in-process token bucket (`slowapi`). Assumes one API worker process; documented as a scaling limitation. | Security: rate limiting on chat. |
| A13 | Auth: JWT HS256, 8-hour expiry, no refresh tokens (re-login). Passwords hashed with bcrypt (cost 12). | Simplicity for a demo; stated as a limitation. |
| A14 | Upload limits: 25 MB, PDF magic-byte `%PDF-` check plus `application/pdf`, max 500 pages. | Security/robustness. |
| A15 | Seed corpus is synthetic, deterministic and fictional ("NH-XX Four-Laning"): ~25 PDFs, ~600 pages, generated at container start into a shared volume. Re-running is byte-identical. | Reproducible demo and eval. |
| A16 | OCR (Tesseract `eng`) runs only on pages whose text layer is shorter than 40 non-whitespace characters; those chunks get `chunk_type=ocr`. | R2. |
| A17 | Tables are detected with `PyMuPDF.find_tables()`, stored as one chunk with `table_json = {headers, rows, page, bbox}`, never split, `chunk_type=table`. | R2 + variant B contract. |
| A18 | Chunking is clause-aware: a new chunk starts at a clause number matching `^(\d+(?:\.\d+)*)\.?\s`. Target 800 tokens. There is **no overlap**: chunks are clause-scoped, so overlap would duplicate whole clauses. | R2. Trade-off recorded in README §10. |
| A19 | Fusion is RRF with `k=60` over top-30 vector + top-30 keyword candidates. Cross-encoder rerank is behind `RERANK=off` (default off for CPU budget). | Best practice, cheap. |
| A20 | The no-answer gate is a **cosine** gate (`MIN_COSINE`, default 0.30) plus the model's `not_found`, never an RRF-score gate. Threshold is recalibrated by `make eval` and recorded in `eval/results/latest.md`. | ASSIGNMENT_REVIEW G1. |
| A21 | Queue is Postgres-based (`SELECT ... FOR UPDATE SKIP LOCKED`) in a `jobs` table. No Celery/Redis. Worker retries 3× with exponential backoff, then marks `failed` with a human-readable reason. | Fewer moving parts for `docker compose up`. |
| A22 | Frontend runs as a Vite build served by nginx (`web` container) on `:5173` in dev via the Vite dev server proxied by compose; pdf.js is `react-pdf` (pdf.js 4.x). | R: React + Vite + pdf.js. |
| A23 | Highlighting uses stored bbox when present, else a pdf.js text-layer search for the first 60 characters of the chunk. | R4. |
| A24 | Hindi query support is **not** implemented in v1; a `QueryTranslator` hook exists and is a no-op by default. | Declared stretch. |
| A25 | Eval metrics are defined as: Recall@5 = fraction of questions where a retrieved chunk covers `expected_page` in `expected_document`; Citation accuracy = cited page set intersects `expected_page` in `expected_document`; No-answer correctness = `not_found` iff the question is labelled `unanswerable`; Latency = p50 wall-clock of retrieval+generation with `LLM_PROVIDER=mock`. | R9. |
| A26 | The "panel scenario" is an automated pytest E2E test (`backend/tests/test_panel_scenario.py`) using the MOCK provider and the seeded corpus, plus a rehearsable UI checklist in `DEMO_SCRIPT.md`. | R10. |
| A27 | `audit_log` is append-only via a `BEFORE UPDATE OR DELETE` trigger that raises, plus revoked grants for the app role. | Data model note. |
| A28 | Seed passwords are `Demo@1234` for every demo account and are printed in the README. They are demo-only. | Reproducibility. |
| A29 | Git repository is initialised locally; nothing is pushed to a remote without explicit instruction. | No irreversible external actions. |
| A30 | Money is stored as integer micro-USD; timestamps are `timestamptz`; all ids are UUIDv4 except deterministic seed ids (uuid5). | Consistency. |
| A31 | Token counts are approximated as `len(text) // 4` (`domain/text.estimate_tokens`) so chunking and cost telemetry need no tokenizer dependency. | Deterministic, dependency-free. |
| A32 | The DB is the only source of truth for citations; the model never emits a title or page number. Any page/title in the answer payload is server-rendered. | R4. |
| A33 | `eval/questions.json` stores `expected_page: null` and the harness resolves it at run time from `expected_document` + `expected_snippet`, reporting the resolved page in `latest.md`. | The corpus is generated, so hard-coded page numbers would rot; the snippet is the real ground truth. |
| A34 | The upload form accepts either a package UUID or a package code (`PKG-1`); the server resolves the code. | The UI offers human-readable codes. |
| A35 | The PDF file route accepts the JWT as `?token=` in addition to the `Authorization` header, because pdf.js cannot set headers on `<Document file>`. Access is still checked before the first byte. | Documented as a limitation (README §10). |
