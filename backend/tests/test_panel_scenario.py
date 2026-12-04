"""The panel walkthrough, as an automated test.

Five questions that only the full pipeline can answer, then a document
replacement that must leave no trace of the old text.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest
import pytest_asyncio
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import select

from app.core.clock import FixedClock
from app.core.config import settings
from app.ingestion.indexer import index_version
from app.models.amendment import Amendment
from app.models.chunk import Chunk
from app.models.document import Document, DocumentVersion
from app.models.user import User
from app.schemas.chat import ChatRequest
from app.services.chat_service import answer_stream
from tests.factories import TODAY, make_chunk, make_document, make_package, make_user

TABLE = {
    "headers": ["Layer", "Test", "Minimum Frequency", "Acceptance Criterion"],
    "rows": [
        ["WMM", "Density", "1 per 250 m3", "97% of MDD"],
        ["DBM", "Density", "1 per 100 m3", "98% of MDD"],
    ],
    "n_rows": 2,
    "n_cols": 4,
}

TABLE_MARKDOWN = (
    "| Layer | Test | Minimum Frequency | Acceptance Criterion |\n"
    "| --- | --- | --- | --- |\n"
    "| WMM | Density | 1 per 250 m3 | 97% of MDD |\n"
    "| DBM | Density | 1 per 100 m3 | 98% of MDD |"
)


@dataclass
class Corpus:
    head: User
    engineer1: User
    engineer2: User
    spec_chunk: Chunk
    circular_chunk: Chunk
    table_chunk: Chunk
    ocr_chunk: Chunk
    pkg2_chunk: Chunk


@pytest_asyncio.fixture
async def corpus(session) -> Corpus:
    pkg1 = await make_package(session, "PKG-1")
    pkg2 = await make_package(session, "PKG-2")

    await make_user(session, "admin@demo.com", "admin")
    engineer1 = await make_user(session, "engineer1@demo.com", "engineer", [pkg1])
    engineer2 = await make_user(session, "engineer2@demo.com", "engineer", [pkg2])
    head = await make_user(session, "headoffice@demo.com", "head_office")

    spec = await make_document(session, title="Technical Specification")
    spec_chunk = await make_chunk(
        session,
        spec,
        "8.4.2 Compaction of DBM. The DBM layer shall be compacted to a minimum of 98% of "
        "the maximum dry density determined by the Modified Proctor test.",
        page=118,
        clause_no="8.4.2",
    )

    circular = await make_document(
        session,
        title="Circular C-01/2025",
        doc_type="circular",
        effective_date=date(2025, 6, 1),
    )
    circular_chunk = await make_chunk(
        session,
        circular,
        "Clause 8.4.2 of the Technical Specification shall be read as follows: the DBM "
        "layer shall be compacted to a minimum of 97% of the maximum dry density.",
        page=2,
        clause_no="1",
    )

    session.add(
        Amendment(
            circular_document_id=circular.id,
            target_document_id=spec.id,
            target_clause_no="8.4.2",
            change_type="modify",
            effective_date=date(2025, 6, 1),
            change_summary="DBM compaction reduced from 98% to 97% of MDD",
            old_text="minimum of 98% of the maximum dry density",
            new_text="minimum of 97% of the maximum dry density",
            circular_chunk_id=circular_chunk.id,
        )
    )

    quality = await make_document(session, title="Quality Manual", doc_type="quality_manual")
    table_chunk = await make_chunk(
        session,
        quality,
        TABLE_MARKDOWN,
        page=12,
        chunk_type="table",
        table_json=TABLE,
    )

    instructions = await make_document(
        session, title="Site Instructions SI-01 to SI-12", doc_type="minutes"
    )
    ocr_chunk = await make_chunk(
        session,
        instructions,
        "SITE INSTRUCTION SI-07 Trial patch shall be laid over 100 m length for each layer "
        "before commencing regular work.",
        page=7,
        chunk_type="ocr",
        bbox_json={"page": 7, "rotate": 0, "w": 595, "h": 842, "rects": [[100, 200, 400, 230]]},
    )

    pkg2 = await make_document(
        session,
        title="Site Minutes M-07 (Package 2)",
        doc_type="minutes",
        package_scope=pkg2.id,
    )
    pkg2_chunk = await make_chunk(
        session,
        pkg2,
        "For Package 2 only, the joint spacing for the DBM layer is fixed at 3.0 m and no "
        "other spacing shall be adopted without the Engineer's approval.",
        page=2,
    )

    await session.commit()
    return Corpus(
        head=head,
        engineer1=engineer1,
        engineer2=engineer2,
        spec_chunk=spec_chunk,
        circular_chunk=circular_chunk,
        table_chunk=table_chunk,
        ocr_chunk=ocr_chunk,
        pkg2_chunk=pkg2_chunk,
    )


async def ask(session, user, question: str, as_on: date = TODAY):
    events: list[tuple[str, dict]] = []
    async for event, data in answer_stream(
        session, user, ChatRequest(question=question, as_on=as_on), FixedClock(as_on)
    ):
        events.append((event, data))
    return events


def texts(events) -> str:
    return " ".join(data["text"] for event, data in events if event == "statement")


def citations(events) -> list[dict]:
    return [data for event, data in events if event == "citation"]


@pytest.fixture(autouse=True)
def _tuning(monkeypatch):
    # The fixture corpus is tiny and uses hash embeddings; the point of these
    # tests is the pipeline, not the similarity calibration.
    monkeypatch.setattr(settings, "min_cosine", 0.0)
    monkeypatch.setattr(settings, "not_found_min_latency_ms", 0)


async def test_1_amended_clause_uses_the_new_rule_and_cites_both(session, corpus):
    events = await ask(session, corpus.head, "What compaction is required for the DBM layer?")

    amendment_events = [data for event, data in events if event == "amendment"]
    assert amendment_events, "the amendment banner should fire"
    assert amendment_events[0]["circular_title"] == "Circular C-01/2025"
    assert amendment_events[0]["new_text"] == "minimum of 97% of the maximum dry density"

    answer = texts(events)
    assert "97%" in answer, answer
    assert "amended by" in answer.lower()

    cited_documents = {citation["document_id"] for citation in citations(events)}
    assert str(corpus.spec_chunk.document_id) in cited_documents
    assert str(corpus.circular_chunk.document_id) in cited_documents


async def test_2_restricted_minutes_are_not_found_and_do_not_leak(session, corpus):
    events = await ask(
        session, corpus.engineer1, "What is the joint spacing for the DBM layer in Package 2?"
    )

    not_found = [data for event, data in events if event == "not_found"]
    assert not_found, "engineer1 must not be answered from a PKG-2 document"
    assert not_found[0]["message"] == "I could not find this in the documents."

    assert "3.0 m" not in texts(events)
    assert "3.0 m" not in str(not_found[0]["closest"])
    assert str(corpus.pkg2_chunk.chunk_id) not in str(not_found[0]["closest"])

    for citation in citations(events):
        assert citation["document_id"] != str(corpus.pkg2_chunk.document_id)


async def test_3_question_absent_from_the_corpus_is_not_found(session, corpus):
    events = await ask(
        session, corpus.head, "What is the maximum speed limit for project vehicles?"
    )

    not_found = [data for event, data in events if event == "not_found"]
    assert not_found
    assert not_found[0]["message"] == "I could not find this in the documents."
    assert texts(events) == ""


async def test_4_scanned_page_is_answered_and_cited(session, corpus):
    events = await ask(session, corpus.head, "What length must the trial patch be laid over?")

    answer = texts(events)
    assert "100 m" in answer, answer

    cited = citations(events)
    assert cited
    assert cited[0]["page"] == 7
    assert cited[0]["title"] == "Site Instructions SI-01 to SI-12"
    assert cited[0]["bbox"] is not None


async def test_5_table_question_reads_the_right_row(session, corpus):
    events = await ask(
        session, corpus.head, "What is the minimum test frequency for DBM density?"
    )

    answer = texts(events)
    assert "1 per 100 m3" in answer, answer
    assert "DBM" in answer

    cited = citations(events)
    assert cited[0]["page"] == 12
    assert cited[0]["title"] == "Quality Manual"


async def test_6_replacement_answers_only_from_the_corrected_version(session, tmp_path):
    document = Document(
        title="Quality Manual Addendum QA-01",
        doc_type="quality_manual",
        authority=3,
        issue_date=date(2025, 2, 1),
        effective_date=date(2025, 2, 1),
        status="queued",
    )
    session.add(document)
    await session.flush()

    def write_pdf(path: Path, sentence: str) -> Path:
        pdf = canvas.Canvas(str(path), pagesize=A4)
        pdf.setFont("Helvetica", 11)
        pdf.drawString(60, 760, "Quality Manual Addendum QA-01")
        pdf.drawString(60, 735, sentence)
        pdf.showPage()
        pdf.save()
        return path

    v1_path = write_pdf(
        tmp_path / "qa_v1.pdf",
        "The acceptance tolerance for the DBM layer density is 0.5% below the specified value.",
    )
    v1 = DocumentVersion(
        document_id=document.id,
        version_no=1,
        file_path=str(v1_path),
        sha256=hashlib.sha256(v1_path.read_bytes()).hexdigest(),
        status="queued",
    )
    session.add(v1)
    await session.flush()
    await session.commit()
    await index_version(session, v1.id)

    before = await ask(
        session, corpus_head(session), "What is the acceptance tolerance for the DBM layer density?"
    )
    assert "0.5%" in texts(before)

    v2_path = write_pdf(
        tmp_path / "qa_v2.pdf",
        "The acceptance tolerance for the DBM layer density is 0.05% below the specified value.",
    )
    v2 = DocumentVersion(
        document_id=document.id,
        version_no=2,
        file_path=str(v2_path),
        sha256=hashlib.sha256(v2_path.read_bytes()).hexdigest(),
        status="queued",
    )
    session.add(v2)
    await session.flush()
    await session.commit()
    await index_version(session, v2.id)

    after = await ask(
        session, corpus_head(session), "What is the acceptance tolerance for the DBM layer density?"
    )
    answer = texts(after)
    assert "0.05%" in answer, answer

    active = list(
        (
            await session.scalars(
                select(Chunk).where(Chunk.document_id == document.id, Chunk.is_active.is_(True))
            )
        ).all()
    )
    assert active
    assert all(chunk.document_version_id == v2.id for chunk in active)


async def corpus_head(session) -> User:
    user = await session.scalar(select(User).where(User.email == "headoffice@demo.com"))
    assert user is not None
    return user
