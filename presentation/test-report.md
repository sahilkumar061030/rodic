# Rodic InfraAI (NH-XX Project Document Assistant) — Verification & Test Report

**Date:** 2026-12-05  
**Environment:** Docker Compose (`db`, `api`, `worker`, `web`, `seeder`) with `.env` from `.env.example` (`LLM_PROVIDER=mock`, `EMBEDDING_MODEL=BAAI/bge-small-en-v1.5`, `VARIANT=A`).  
**Corpus Seeded:** 26 deterministic PDFs, 585 pages, 9,941 active chunks, 6 amendment rows, 4 demo users, 4 packages (`PKG-1` to `PKG-4`).

---

## 1. Automated Tests, Linting & Evaluation

| Check | Command | Result | Notes |
|---|---|---|---|
| Backend Lint | `docker compose run --rm api ruff check app tests` | **PASS** | Passed after fixing `E501` in `backend/app/core/errors.py`. |
| Backend Typecheck | `docker compose run --rm api mypy` | **PASS** | `Success: no issues found in 30 source files` after fixing `amendments.py` and `mock.py`. |
| Backend Tests | `docker compose run --rm api pytest -q` | **PASS (52/52)** | Dedicated `rodic_test` DB; covers access control, amendments, citations, OCR/table extraction, variant A, audit log, replace-document, and panel scenario. |
| Frontend Typecheck | `cd web && npm run lint` (`tsc --noEmit`) | **PASS** | Zero TypeScript errors. |
| Frontend Unit Tests | `cd web && npm test` (`vitest run`) | **PASS (2/2)** | `src/api/sse.test.ts` passed. |
| Evaluation Suite | `docker compose run --rm api python -m eval.run_eval` | **PASS** | 26 questions (`mock` provider): **Recall@5 100.0%**, **Citation accuracy 100.0%**, **No-answer accuracy 100.0%**, **p50 latency 118 ms** (`0` degraded answers). |

---

## 2. End-to-End Browser Flow Results (Chrome via Playwright)

Screenshots saved in `presentation/assets/` (desktop `1920x1080`, mobile `375x812`, zero browser chrome/taskbars).

| Flow | Test Input / Action | Status | Observed Behaviour & Screenshot |
|---|---|---|---|
| Login as Engineer (`PKG-1`) | Click `Engineer · PKG-1` (`engineer1@demo.com` / `Demo@1234`) → Sign in | **PASS** | Header confirms `Scoped to PKG-1 + shared documents`. (`00-login.png`, `01-empty-state.png`) |
| Exact Clause Lookup | `"What does clause 13.3 say?"` | **PASS** | Verbatim Clause `13.3` returned (`43 ms`) with `LATEST RULE IN FORCE` banner (`Circular C-04/2025`, `28 days → 21 days`) and citation chips. (`02-exact-clause.png`) |
| Amended Rule (Prompt Clause `406.3`) | `"What is the current compaction requirement for WMM under clause 406.3?"` | **PARTIAL / CORPUS MISMATCH** | Clause `406.3` does not exist in the seeded corpus (WMM compaction is Clause `7.3.1`). System safely refused with `"I could not find this in the documents."` and surfaced closest WMM Clause `7.3.1` / `Circular C-05/2025` passages. |
| Amended Rule (Actual WMM Clause `7.3.1`) | `"What is the minimum compaction for the WMM layer?"` | **PASS** | Returned Clause `7.3.1` + `LATEST RULE IN FORCE` amber banner (`Circular C-05/2025`, `97% → 98% MDD`) and clickable circular/spec citations. (`03-amended-rule.png`) |
| Quality Table (Prompt `DBM Bitumen Content`) | `"What is the test frequency for DBM Bitumen Content?"` | **PARTIAL / CORPUS MISMATCH** | Table 4.2 in the seeded `Quality Manual` has `DBM | Density | 1 per 100 m3` (no `Bitumen Content` row). System returned `Circular C-03/2025` DBM density frequency (`1 per 150 m3`). |
| Quality Table (Actual `DBM Density`) | `"What is the minimum test frequency for DBM density?"` | **PASS** | Returned full Markdown Table 4.2 (`Quality Manual, p.1`) + `Circular C-03/2025` update. Clicking `Quality Manual, p.1` highlighted Table 4.2 in amber. (`04-quality-table.png`) |
| Access Control (Prompt `Borrow Area B-4`) | `"What royalty waiver was approved for Borrow Area B-4 at km 28+400?"` | **PASS (NO-ANSWER)** | Not present in corpus; cleanly returned `"I could not find this in the documents."` with no hallucination. |
| Access Control (Actual `PKG-2` Restriction) | `"What is the joint spacing for the DBM layer in Package 2?"` as `engineer1@demo.com` (`PKG-1`) | **PASS** | Fact exists in `Site Minutes M-07 (Package 2)` (`3.0 m`), but SQL ACL filtered it out. Returned `"I could not find this in the documents."` with zero leakage in closest passages. (`06-access-control.png`) |
| Citation → PDF Viewer + Highlight | Click `Contract Conditions · cl. 13.3, p.1` | **PASS (AFTER FIX)** | Opened `Contract Conditions` (`page 1 of 60`) with bounding-box highlight over `13.3 Engineer's decision`. (`05-source-viewer.png`) |
| Dark Mode | `emulateMedia(color_scheme="dark")` + DOM inspection | **NOT IMPLEMENTED** | `web/tailwind.config.js` and `web/src/index.css` only implement light mode (`color-scheme: light`); no dark-mode toggle or `dark:` classes exist. |
| Mobile View (`375x812`) | Resize viewport to `375x812` and ask Clause `13.3` | **PASS (MINOR UI NOTE)** | Responsive layout fits cleanly with `0` horizontal overflow (`07-mobile-view.png`). Minor note: 1-row textarea placeholder wraps onto a second clipped line at 375px width. |

---

## 3. Bugs & Issues Fixed During Verification

1. **`backend/app/core/errors.py:73`** — Fixed `ruff` `E501` line-length violation (`101 > 100` chars) by extracting `msg = error.get("msg", "invalid")`.
2. **`backend/app/domain/amendments.py:58`** — Removed unused `# type: ignore[union-attr]` flagged by `mypy` (`[unused-ignore]`).
3. **`backend/app/llm/mock.py:95-101`** — Fixed `mypy` `[assignment]` error where variable `sentence` (inferred as `str` from loop) was reassigned to `list[str]` by renaming to `second_sentences`.
4. **`web/nginx.conf:26-31`** — **Critical runtime fix:** `nginx:alpine` served `pdf.worker.min-*.mjs` with `Content-Type: application/octet-stream`, causing Chrome strict MIME checking to block the `pdf.js` ES module worker and breaking the PDF viewer. Added an explicit `location ~* \.mjs$` block with `default_type application/javascript;`.
