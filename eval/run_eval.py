"""Evaluation harness.

Runs retrieval + answering for every question in eval/questions.json against a
seeded database and writes eval/results/latest.md.

Metrics (defined in docs/ASSUMPTIONS.md A25):
  Recall@5            expected page appears in the top-5 retrieved chunks
  Citation accuracy   the answer cites the expected page
  No-answer accuracy  not_found exactly for unanswerable questions
  p50 latency         wall clock of one full answer
"""

from __future__ import annotations

import asyncio
import json
import statistics
import sys
from datetime import date
from pathlib import Path

from app.core.clock import FixedClock
from app.core.config import settings
from app.core.db import SessionLocal, engine
from app.domain.access import scope_for
from app.domain.scored import RetrievalContext
from app.domain.variants.registry import get_variant
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.user import User
from app.retrieval.pipeline import retrieve
from app.schemas.chat import ChatRequest
from app.services.chat_service import answer_stream
from sqlalchemy import select

QUESTIONS = Path(__file__).with_name("questions.json")
RESULTS = Path(__file__).with_name("results")


async def resolve_page(session, question: dict) -> int | None:
    """Find the page the ground truth lives on, from the indexed corpus.

    A clause number is the strongest signal (an amended clause's snippet quotes
    the *circular* wording, not the page in the target document), so try that
    first and fall back to a whitespace-tolerant snippet match.
    """
    document = question.get("expected_document")
    if not document:
        return None

    def by_document(stmt):
        return stmt.join(Document, Document.id == Chunk.document_id).where(
            Document.title == document, Chunk.is_active.is_(True)
        )

    clause = question.get("expected_clause")
    if clause:
        page = (
            await session.scalars(
                by_document(select(Chunk.page_start)).where(Chunk.clause_no == clause).limit(1)
            )
        ).first()
        if page is not None:
            return int(page)

    snippet = question.get("expected_snippet")
    if not snippet:
        return None
    # Stored chunk text wraps lines and repeats spaces; match word-by-word.
    words = [w.replace("%", "") for w in snippet.split()[:7]]
    words = [w for w in words if w]
    if not words:
        return None
    page = (
        await session.scalars(
            by_document(select(Chunk.page_start))
            .where(Chunk.content.ilike("%" + "%".join(words) + "%"))
            .limit(1)
        )
    ).first()
    return int(page) if page is not None else None


def covers(chunk_pages: tuple[int, int], page: int | None) -> bool:
    if page is None:
        return False
    return chunk_pages[0] <= page <= chunk_pages[1]


async def run_question(session, question: dict, conversation_id: str | None) -> dict:
    user = await session.scalar(select(User).where(User.email == question["user"]))
    if user is None:
        raise RuntimeError(f"Seed user missing: {question['user']}")

    as_on = date.fromisoformat(question["as_on"])
    clock = FixedClock(as_on)

    scope = await scope_for(session, user)
    ctx = RetrievalContext(
        query=question["question"],
        scope=scope,
        as_on=as_on,
        top_k=settings.retrieval_top_k,
        min_cosine=settings.min_cosine,
    )
    result = await retrieve(session, ctx, get_variant())

    expected_page = question.get("resolved_page")
    recall = any(
        chunk.title == question.get("expected_document") and covers((chunk.page_start, chunk.page_end), expected_page)
        for chunk in result.chunks
    )

    statements: list[str] = []
    citations: list[dict] = []
    not_found = False
    latency_ms = 0
    degraded = False
    new_conversation = conversation_id

    async for event, payload in answer_stream(
        session,
        user,
        ChatRequest(question=question["question"], conversation_id=conversation_id, as_on=as_on),
        clock,
    ):
        if event == "meta":
            new_conversation = payload["conversation_id"]
        elif event == "statement":
            statements.append(payload["text"])
        elif event == "citation":
            citations.append(payload)
        elif event == "not_found":
            not_found = True
        elif event == "done":
            latency_ms = payload["latency_ms"]
            degraded = payload["degraded"]

    cited_expected = any(
        c.get("title") == question.get("expected_document")
        and expected_page is not None
        and c.get("page") == expected_page
        for c in citations
    )
    amended = bool(result.amendments)

    return {
        "id": question["id"],
        "tag": question["tag"],
        "question": question["question"],
        "expected_document": question.get("expected_document"),
        "expected_page": expected_page,
        "recall": recall,
        "cited_expected": cited_expected,
        "not_found": not_found,
        "unanswerable": bool(question.get("unanswerable")),
        "latency_ms": latency_ms,
        "degraded": degraded,
        "amended": amended,
        "answer": " ".join(statements)[:220],
        "citations": len(citations),
        "conversation_id": new_conversation,
    }


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


async def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    data = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    questions = data["questions"]

    rows: list[dict] = []
    conversations: dict[str, str | None] = {}

    async with SessionLocal() as session:
        for question in questions:
            question["resolved_page"] = await resolve_page(session, question)
            parent = question.get("follow_up_to")
            conversation_id = conversations.get(parent) if parent else None
            outcome = await run_question(session, question, conversation_id)
            conversations[question["id"]] = outcome["conversation_id"]
            rows.append(outcome)
            flag = "ok " if outcome["recall"] or outcome["unanswerable"] else "MISS"
            print(f"{flag} {question['id']:26s} p={outcome['expected_page']} "
                  f"nf={outcome['not_found']} lat={outcome['latency_ms']}ms")

    scorable = [r for r in rows if r["expected_page"] is not None and not r["unanswerable"]]
    recall = sum(1 for r in scorable if r["recall"]) / len(scorable) if scorable else 0.0
    citation = (
        sum(1 for r in scorable if r["cited_expected"]) / len(scorable) if scorable else 0.0
    )
    no_answer = sum(
        1 for r in rows if (r["not_found"] == r["unanswerable"])
    ) / len(rows)
    latencies = [r["latency_ms"] for r in rows if r["latency_ms"] > 0]
    p50 = int(statistics.median(latencies)) if latencies else 0

    degraded = sum(1 for r in rows if r["degraded"])
    if degraded > len(rows) * 0.1:
        print(
            f"WARNING: {degraded}/{len(rows)} answers were degraded; these numbers "
            "understate quality.",
            file=sys.stderr,
        )

    verdict = []
    for threshold, value, name in (
        (0.80, recall, "Recall@5"),
        (0.75, citation, "Citation accuracy"),
        (0.85, no_answer, "No-answer correctness"),
    ):
        verdict.append(("PASS" if value >= threshold else "BELOW") + f" {name} target {pct(threshold)}")

    lines = [
        "# Evaluation — latest run",
        "",
        f"- Corpus: {data['meta']['corpus']}",
        f"- Questions: {len(rows)}",
        f"- Provider: `{settings.llm_provider}` / `{settings.llm_model}`",
        f"- Embeddings: `{settings.embedding_model}` ({settings.embedding_backend})",
        f"- Variant: `{settings.variant.upper()}`",
        f"- MIN_COSINE: {settings.min_cosine}",
        f"- Degraded answers: {degraded}",
        "",
        "## Headline numbers",
        "",
        "| Metric | Value | Target |",
        "|---|---|---|",
        f"| Recall@5 | {pct(recall)} | 80% |",
        f"| Citation accuracy | {pct(citation)} | 75% |",
        f"| No-answer correctness | {pct(no_answer)} | 85% |",
        f"| p50 latency | {p50} ms | — |",
        "",
        *[f"- {v}" for v in verdict],
        "",
        "## Per question",
        "",
        "| id | tag | doc | page | recall | cited | not_found | latency |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['id']} | {row['tag']} | {row['expected_document'] or '—'} | "
            f"{row['expected_page'] if row['expected_page'] is not None else '—'} | "
            f"{'yes' if row['recall'] else 'no'} | "
            f"{'yes' if row['cited_expected'] else 'no'} | "
            f"{'yes' if row['not_found'] else 'no'} | {row['latency_ms']} ms |"
        )

    lines += ["", "## Answers", ""]
    for row in rows:
        lines.append(f"**{row['id']}** — _{row['question']}_")
        lines.append("")
        lines.append(f"> {row['answer'] or '(no answer)'}")
        lines.append("")

    (RESULTS / "latest.md").write_text("\n".join(lines), encoding="utf-8")
    (RESULTS / "latest.json").write_text(
        json.dumps({"metrics": {"recall5": recall, "citation": citation,
                                "no_answer": no_answer, "p50_ms": p50},
                    "rows": rows}, indent=2),
        encoding="utf-8",
    )

    print()
    print(f"Recall@5             {pct(recall)}")
    print(f"Citation accuracy    {pct(citation)}")
    print(f"No-answer accuracy   {pct(no_answer)}")
    print(f"p50 latency          {p50} ms")
    print(f"written to {RESULTS / 'latest.md'}")
    return 0


async def _main() -> int:
    try:
        return await main()
    finally:
        await engine.dispose()


def run() -> None:
    raise SystemExit(asyncio.run(_main()))


if __name__ == "__main__":
    run()
