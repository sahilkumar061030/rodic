# Assignment Review — what the brief gets right, and the 16 gaps that will be probed

Status: Phase 0 deliverable. Reviewed the brief as written (the referenced
`/docs/assignment.pdf` is not present in this workspace — see ASSUMPTIONS A1).

This document is the "check the assessment accordingly" step: it grades the
specification itself, because a panel grades the *implementation of the spec*,
including the places the spec is silent. Every gap below is resolved explicitly
in `docs/ASSUMPTIONS.md` and implemented in a named file.

---

## 1. What the brief already does well

| Strength | Why it matters for grading |
|---|---|
| Single Postgres for relational + vector + FTS | One SQL statement carries the access filter to both retrieval arms. This is the single strongest architectural decision in the brief and should be argued out loud in the demo. |
| Structured JSON answer with per-statement `chunk_ids` | Makes hallucination *mechanically detectable* instead of a vibe. Server-side validation is the differentiator versus every "chat with your PDF" demo. |
| Replace-document as one transaction with `is_active` | Forces the student to understand that an index is a derived state, not the source of truth. |
| Amendments table rather than "just re-upload the circular" | Enables "latest rule wins" with a proof of what changed (old → new). |
| 404 not 403 on restricted documents | Correct: 403 confirms existence. |
| Mock LLM provider | The only way `make test` and CI can be green with no key. Non-negotiable. |
| Eval with 25 labelled questions | Turns "it works" into numbers on a slide. |

## 2. Gaps in the brief (each resolved in this build)

### G1 — RRF scores are not comparable to a fixed threshold
R5 says "if best retrieval score < threshold". RRF returns `Σ 1/(60+rank)`, a
number whose scale depends on how many arms returned results, not on relevance.
A fixed 0.35 cut on an RRF score is meaningless.

**Resolution:** the gate is applied twice. (a) A *pre-fusion* gate on the raw
cosine similarity of the best vector hit (`MIN_COSINE`, default 0.30), which is
an absolute, calibrated quantity. (b) A *post-answer* gate: the model's
`not_found` flag. Fused RRF score is only used for ranking, never for gating.
See `backend/app/retrieval/pipeline.py`.

### G2 — "Amendment" cannot only modify an existing clause
Circulars also *insert* new clauses and *delete* clauses. A clause-keyed table
with a mandatory `target_clause_no` cannot express that.

**Resolution:** `amendments.change_type ∈ {modify, insert, delete}`. For
`insert`, `target_clause_no` is the new clause number. Retrieval treats an
inserted clause as retrievable in its own right (the circular chunk is indexed
normally); only `modify`/`delete` need resolution against the target.

### G3 — Replacing a document that is the target of amendments
R3 swaps `chunks`. Nothing in the brief repoints `amendments.target_document_id`
when the target is replaced, so amendments silently detach.

**Resolution:** version replacement keeps `document_id` stable (it must — that
is the point of `current_version_id`), so amendments keyed on `document_id` +
`clause_no` survive by construction. A test asserts this (T-R3-3).

### G4 — Variant D needs a defined document authority order
"Two same-rank documents disagree" presupposes a rank. The brief never defines
one.

**Resolution:** `doc_type` carries authority: `contract(1) > specification(2) >
quality_manual(3) > minutes(4) > circular(5)`. Stored as `documents.authority`
(integer, derived on upload, overridable by admin). Variant D fires only when
authority is *equal* and neither document amends the other.

### G5 — Streaming vs. validating structured JSON
"If the LLM returns JSON, validate every chunk_id" and "stream tokens as
generated" are in tension: you cannot refuse a statement after the user has
read it.

**Resolution:** stream at *statement* granularity, not token granularity. The
model is asked for JSON Lines (`{"op":"statement",...}` per line); the server
validates each line as it completes, then emits `event: statement`. Invalid
statements are dropped silently and counted in `messages.dropped_statements`.
UI shows a typing indicator per pending statement. Documented in
ARCHITECTURE §6.3.

### G6 — Threshold gate leaks via shape
If "not found" returns in 80 ms and a real answer in 4 s, an attacker learns
whether a restricted document matched.

**Resolution:** the not-found path is padded to a configurable floor
(`NOT_FOUND_MIN_LATENCY_MS`, default 400) and always returns the same JSON/SSE
shape with `closest_passages: []`.

### G7 — `tsv` must be maintained, not just declared
The brief's data model lists `tsv tsvector` but no mechanism.

**Resolution:** a generated column
`tsv GENERATED ALWAYS AS (to_tsvector('english', coalesce(content,''))) STORED`
plus an explicit `search_vector` rebuild on update. GIN index on it.

### G8 — OCR page numbering
OCR pages are rendered to pixmaps; the naive implementation loses the page
number or offsets it by one.

**Resolution:** `extract.py` iterates `doc[i]` with the 0-based PyMuPDF index
and writes `page_start = page_end = i + 1`. Test T-R2-2 asserts page numbers on
a known 3-page fixture and on the 2 scanned seed pages.

### G9 — Multi-page clauses
A clause spanning pages 7–8 must still carry both page numbers and one
`clause_no`.

**Resolution:** chunker emits `page_start`/`page_end`; citations render
`[Title, p.7–8]`. Eval's page match is a containment test, not equality.

### G10 — `bbox_json` is in PDF points, viewer is in CSS pixels
Highlight overlay drifts when zoomed or when the page has a non-zero
`/Rotate`.

**Resolution:** `bbox_json = {page, rotate, w, h, rects:[[x0,y0,x1,y1],...]}`
in unrotated PDF points. The viewer scales by `viewport.scale` and applies
`page.rotate` before drawing. Text-search highlight is the fallback when bbox
is absent (OCR).

### G11 — pdf.js needs Range requests
"No PDF served without an access check" plus pdf.js's byte-range fetching is a
classic 416 loop.

**Resolution:** `GET /documents/{id}/file` is a single authenticated endpoint
that streams with `Accept-Ranges` support against the version's `file_path` on
the shared volume, and sets no `Content-Disposition` leak of the internal path.
Access is checked before the first byte.

### G12 — Alembic cannot create the `vector` extension without rights
`CREATE EXTENSION vector` needs a superuser; the app role must not have it.

**Resolution:** `docker/postgres/init/00_extensions.sql` runs in the initdb
phase as `postgres`. Migrations only *assert* the extension exists and fail
loudly with a fix-it message if not.

### G13 — Tests need a database that is not the dev database
Running pytest against the compose DB wipes the demo.

**Resolution:** tests create a per-session schema `test_<uuid>` with
`search_path` set, apply migrations once, and drop it at teardown. One
container, isolated schemas, parallel-safe.

### G14 — Free-tier LLM limits
Gemini free tier returns 429 under a 25-question eval.

**Resolution:** `GeminiProvider` retries with exponential backoff + jitter on
429/503 (3 attempts), then falls back to `MockProvider` and marks the message
`degraded=true`. `make eval` reads that flag and refuses to print numbers if
>10% of answers were degraded.

### G15 — Idempotent ingestion
R1 says "idempotent indexing (re-run safe)" but the queue can double-deliver.

**Resolution:** `document_versions.sha256` unique per `(document_id, sha256)`;
`chunks` are written inside the job transaction after
`DELETE FROM chunks WHERE document_version_id = :id`; a re-run produces
byte-identical rows because chunk ids are `uuid5(namespace, sha256|page|idx)`.

### G16 — Variant B needs row identity, not just a table dump
"Answer shows that table row" requires knowing which row answered the question.

**Resolution:** `table_json = {headers:[...], rows:[[...]], bbox, page}` and the
table chunk's `metadata.row_index` is filled by the variant module at answer
time; the UI renders that single `<tr>` highlighted from the stored JSON.

---

## 3. Verdict

The brief is a well-designed, gradeable spec with a genuinely hard core (R6 +
R7 + R4 together). It has ~16 unstated decisions that a panel *will* ask about.
All 16 are now decided, numbered in `ASSUMPTIONS.md`, and traceable to a file.

**Recommended add-on for the demo (not scope creep, it is the grading hook):**
show the *rejected* statements counter in the admin metrics screen. "The model
proposed 4 statements, our validator rejected 1 for a fabricated chunk_id" is a
far stronger claim than "our bot doesn't hallucinate".
