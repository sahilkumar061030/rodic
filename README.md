# NH-XX Project Document Assistant (RAG) — cited answers

Graded assignment 3: a document assistant over a fictional road-project corpus
that answers **only** from the documents, cites every statement to a page and
clause, resolves amendments by effective date, and enforces package-level access
control inside the retrieval query.

**Current status: Phase 0 complete (design).** This repository currently
contains the design deliverables only. The application (Phases 1–8) is not yet
scaffolded — `docker compose up` intentionally does not exist yet.

## Read in this order

| Document | What it settles |
|---|---|
| [`docs/ASSUMPTIONS.md`](docs/ASSUMPTIONS.md) | 32 numbered decisions where the brief is silent |
| [`docs/ASSIGNMENT_REVIEW.md`](docs/ASSIGNMENT_REVIEW.md) | 16 real gaps in the brief and how each is closed |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Containers, layers, retrieval pipeline, SSE contract, security boundaries |
| [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) | ERD, every index and why, DB-enforced invariants |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | 8 phases, 9 gates, 15-row risk register |
| [`docs/STACK_GUIDE.md`](docs/STACK_GUIDE.md) | What each library is for, and what was rejected |
| [`docs/ANTIGRAVITY_PROMPT.md`](docs/ANTIGRAVITY_PROMPT.md) | Copy-paste build brief with module contracts and test matrix |

## The one decision that drives everything

Access control is a **SQL predicate**, not a filter applied after retrieval:

```sql
-- used unchanged by the vector arm, the keyword arm, the exact-clause
-- lookup, the amendment lookup, the citation resolver and the PDF route
(chunks.package_scope IS NULL OR chunks.package_scope = ANY(:user_packages))
```

That is only possible because relational rows, 384-dim vectors and the
`tsvector` all live in one PostgreSQL 16 instance. Nothing outside a user's
allowed set can reach the LLM prompt, the closest-passages list, or a log line.

## Variant

**Variant A** — a question naming a clause returns that clause word for word
from an exact lookup, even when vector search ranks another passage higher.
Variants B, C and D are interface-only (`domain/variants/base.py`), switchable
with `VARIANT=A|B|C|D`; see Assumption A2/A3.

## Requires

Docker Desktop (compose v2) · ~6 GB free disk (embedding model + images) ·
no API key for the default configuration (`LLM_PROVIDER=mock`).

## Next step

Approve Phase 0, then Phase 1 scaffolds the monorepo, migrations, health
endpoints and `docker compose up`.
