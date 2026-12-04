# Demo script — 4 minutes

Rehearse twice. Keep two browser tabs open: the app, and `eval/results/latest.md`.
Have the panel scenario printed; the questions below are exactly the ones in
`backend/tests/test_panel_scenario.py`.

Pre-flight (do this 5 minutes before, not on camera):

```bash
docker compose up -d
docker compose ps            # db, api, worker, web healthy; seeder exited 0
curl -s localhost:8000/health/db   # {"db":"ok","vectors":"ok","fts":"ok"}
```

Tab 1: http://localhost:5173 — signed in as `headoffice@demo.com` / `Demo@1234`.
Tab 2: the repository open at `backend/app/retrieval/pipeline.py`.
Tab 3: `docs/eval` or the terminal running `make eval` if you want to show it live.

---

## 0:00 – 0:25 · What this is (25 s)

> "A document assistant for an NH-XX four-laning project. 26 documents, about
> 600 pages: contract conditions, technical specification, quality manual with
> tables, six circulars that amend specific clauses, and site minutes that are
> restricted to one package.
>
> Three things matter: every statement is cited to a page; an amendment that is
> in force beats the original clause; and an engineer cannot see another
> package's documents — not in the answer, not in the citations, not in the
> closest passages."

Do **not** explain the architecture here. Show one answer instead.

## 0:25 – 1:10 · The five graded questions (45 s)

Ask, in this order, pausing only long enough for the chips to appear.

**1. Amended clause** — `What compaction is required for the DBM layer?`

> "The specification says 98 % of maximum dry density. Circular C-01/2025
> reduced it to 97 % from June 2025. The amber banner is the amendment; the
> answer states both numbers and what changed, and there are two citation chips:
> the clause and the circular."

Click both chips: the PDF pane jumps to the page with the passage highlighted.

**2. Restricted** — sign out, sign in as `engineer1@demo.com`, ask
`What is the joint spacing for the DBM layer in Package 2?`

> "That fact exists — in a minutes document tagged to Package 2. Engineer 1 is
> Package 1. The answer is the fixed no-answer sentence, and the closest
> passages contain no hint of 3.0 m. The filter is a SQL predicate inside both
> search arms, not a post-filter."

**3. No answer** — `What is the maximum speed limit for project vehicles?`

> "Not in the documents. Same sentence, plus the nearest passages so the user
> can see what *was* found and judge for themselves."

**4. Scanned page** — back to `headoffice@demo.com`, ask
`What length must the trial patch be laid over?`

> "Those two pages are images with no text layer. Tesseract OCR'd them, the chunk
> is tagged `ocr`, and the citation still points at page 7 and highlights it."

**5. Table** — `What is the minimum test frequency for DBM density?`

> "That is Table 4.2 of the quality manual. PyMuPDF found the ruled table, it is
> stored as one chunk with a JSON representation so it can never be split, and
> the answer is the DBM row — 1 per 100 m³, not the WMM row above it."

## 1:10 – 1:45 · Variant A, word for word (35 s)

Ask `What does clause 13.3 say?`

> "Notice there is no paraphrase. For a clause query I don't call the model at
> all: the exact lookup returns the clause text and the server streams it
> verbatim. That is variant A. It works even when the vector ranking prefers a
> different passage, because the exact lookup runs before fusion and short-circuits
> it."

Show tab 2 (`pipeline.py`, top of `retrieve`):

> "Three lines: if the variant recognises the query, use its candidates and skip
> hybrid search. Everything variant-specific lives in `domain/variants/variant_a.py`
> — one file, no imports from services."

## 1:45 – 2:30 · Replace a document (45 s)

Sign in as `admin@demo.com` → **Documents**.

Point at a `ready` badge, then the Quality Manual Addendum row → **Replace** →
choose `quality_addendum_v2.pdf` (in the seeder volume; if the picker cannot
see it, use `Site Minutes M-01` and re-upload any corrected PDF).

> "One transaction: the new version is indexed first, then the old chunks are
> deactivated and the pointer is swapped. The unique partial index allows only
> one active version, and a trigger refuses any active chunk that does not
> belong to the current version — so a half-applied replacement cannot exist."

Wait for `ready` (badge polls every 3 s), go back to Chat, ask
`What is the acceptance tolerance for the DBM layer density?`

> "0.05 %, from the corrected version. The old text is unreachable — not
> filtered out at display time, but `is_active = false` in the index. There is a
> test for exactly this."

## 2:30 – 3:05 · Numbers (35 s)

`make eval`, then open `eval/results/latest.md`.

> "26 questions. Recall@5, citation accuracy, no-answer correctness, p50 latency.
> The page each question should hit is resolved from the indexed corpus, so
> regenerating the PDFs cannot quietly invalidate the labels."

Read the four numbers off the slide. Say which ones are below target and why, if
any — an honest miss is worth more than four perfect numbers with no
explanation.

## 3:05 – 3:35 · The bit panels actually probe (30 s)

Ask: *"How do you know the model can't invent a citation?"*

> "The model never writes a title or a page. It emits `chunk_ids`, and the server
> checks each one against the authorised retrieved set. A statement citing
> anything else is dropped and counted — you can see the count under the answer
> and in the admin metrics. Titles and pages are rendered from the database
> rows."

Ask: *"What happens if the model returns prose instead of JSON?"*

> "The line parser rejects it, no statement is emitted, and the answer becomes
> the no-answer sentence. A malformed answer degrades to 'not found', never to
> an uncited claim."

## 3:35 – 4:00 · Close (25 s)

> "Trade-offs I'd call out: one API process, so the rate limiter is in-memory;
> package scoping is per document, not per clause; and the reranker is off by
> default for CPU budget. The one I'd fix first with more time is the PDF token
> in the URL — that should be a short-lived file ticket."

Stop. Do not keep talking.

---

## Fallbacks

| If this breaks | Do this |
|---|---|
| Seeder still running | `docker compose logs -f seeder`; do the talk-track while it finishes, start with question 3 (no answer works with an empty index) |
| LLM key rate-limited | it already falls back to MOCK and marks the answer `degraded`; say so out loud — that is the designed behaviour |
| PDF pane blank | click a different citation chip; check the Network tab shows 206/200 for `/documents/{id}/file` |
| Replace never turns `ready` | `docker compose logs worker --tail 50`; the failure reason is on the document row and in the badge tooltip |
| Total failure | run `make test` and show `test_panel_scenario` output instead — the same five questions, asserted |
