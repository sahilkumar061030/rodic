# Slides outline — 12 slides

Numbers in brackets are what you fill from `eval/results/latest.md` the morning
of the demo. Never present a number you have not just re-run.

---

### 1 · Title
**Cited answers over a contract corpus**
NH-XX Four-Laning document assistant · Variant A · [your name]
One line: *"26 documents, 600 pages, every answer traceable to a page."*

### 2 · The problem
Three failure modes of "chat with your PDF":
1. it paraphrases a clause and gets a number wrong;
2. it answers from a superseded circular;
3. it answers from a document the user is not allowed to see.

> All three are correctness bugs, not UX bugs. State that before showing anything.

### 3 · What I built
- Ingest: PyMuPDF text + page + bbox, `find_tables()`, Tesseract OCR for image pages, clause-aware chunking.
- Retrieve: exact clause lookup → hybrid (pgvector + Postgres FTS) → RRF → top-5.
- Answer: JSON-Lines statements with `chunk_ids`, validated server-side, streamed over SSE.
- Prove: 26-question eval + panel scenario as a test.

### 4 · Architecture (one diagram)
Use the container diagram from `docs/ARCHITECTURE.md §1`.
Say only: *"one database, because the access filter has to be a WHERE clause."*

### 5 · The decision that matters — ACL inside the query
Two boxes side by side: **retrieve-then-filter** (leaks via top-k and via
closest passages) vs **filter-inside-every-arm**.
Paste the actual predicate:
```sql
chunks.package_scope IS NULL OR chunks.package_scope = ANY(:user_packages)
```
Then: *"the same predicate is reused by the vector query, the keyword query, the
exact lookup, the amendment join, the citation resolver and the PDF route."*

### 6 · Grounding — the model cannot invent a citation
Show one model line and the rendered result:
```
{"op":"statement","text":"...97% of MDD.","chunk_ids":["8f2c..."]}
      ↓ server validates against the authorised retrieved set
[Technical Specification · cl. 8.4.2, p.118]
```
Add: unvalidated statements are **dropped and counted**, not shown.

### 7 · Amendments — latest rule wins
Timeline: clause `8.4.2` 98 % → C-01/2025 (2025-06-01) 97 % → C-06/2025 (2025-11-01)
cap 8 %. Show the amber banner from the UI.
One line on chains: `superseded_by` links them; the terminal row in force wins,
and the chain is still reported.

### 8 · Variant A — exact, not approximate
`detect_clauses()` recognises `clause 13.3`, `cl. 13.3`, `13.3 to 13.6`.
The exact path **skips generation entirely**, so the clause cannot be paraphrased.
Show `variant_a.py` — one file, ~180 lines, no imports from services: that is
what makes it safe to change live.

### 9 · Evaluation
Table from `latest.md`:

| Metric | Value | Target |
|---|---|---|
| Recall@5 | [ ] | 80 % |
| Citation accuracy | [ ] | 75 % |
| No-answer correctness | [ ] | 85 % |
| p50 latency | [ ] ms | — |

Plus: 26 questions, tags clause / amended / table / scanned / restricted /
unanswerable / follow-up / conflict. Say what each tag tests.

### 10 · What failed, and what I changed
Pick two real ones from the build:
- RRF scores are not comparable across queries → gated on **cosine** instead,
  because a rank-fusion score has no absolute meaning.
- Streaming tokens cannot be un-said → moved to **statement-level** SSE so a
  statement is validated before the user sees it.
> This slide is the one that separates you from a tutorial. Do not skip it.

### 11 · Limitations
One API process (in-memory rate limit) · variants B/C/D are interfaces only ·
no refresh tokens · English FTS only · zero chunk overlap · PDF token in the URL
should be a short-lived ticket · MOCK numbers measure retrieval, not language.
State them flatly, then say which you would fix first.

### 12 · What I would do next
Ranked, with a reason each:
1. short-lived file tickets (security),
2. cross-encoder rerank behind a flag, measured on the eval set,
3. variant B as the first real second variant (table row/column answers),
4. per-clause scoping if the corpus ever needs it.

Close with the one sentence you want them to remember:
*"Every claim on screen came from a page we can show you, and nothing else did."*
