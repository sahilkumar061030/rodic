"""R3: replacing a document is one swap and leaves nothing from the old version."""

from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import select

from app.ingestion.indexer import index_version
from app.models.chunk import Chunk
from app.models.document import Document, DocumentVersion


def write_pdf(path: Path, sentence: str) -> Path:
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setFont("Helvetica", 11)
    pdf.drawString(60, 770, "Quality Manual Addendum QA-01")
    pdf.drawString(60, 745, sentence)
    pdf.drawString(60, 725, "This addendum supplements the Quality Manual for all bound layers.")
    pdf.showPage()
    pdf.save()
    return path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def _document(session) -> Document:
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
    await session.commit()
    return document


async def test_replacement_swaps_the_index_and_retires_the_old_chunks(session, tmp_path):
    document = await _document(session)

    v1_path = write_pdf(
        tmp_path / "v1.pdf",
        "The acceptance tolerance for the DBM layer density is 0.5% below the specified value.",
    )
    v1 = DocumentVersion(
        document_id=document.id,
        version_no=1,
        file_path=str(v1_path),
        sha256=sha(v1_path),
        status="queued",
    )
    session.add(v1)
    await session.flush()
    await session.commit()

    await index_version(session, v1.id)

    active = list(
        (
            await session.scalars(
                select(Chunk).where(Chunk.document_id == document.id, Chunk.is_active.is_(True))
            )
        ).all()
    )
    assert active, "the first version produced no chunks"
    assert any("0.5%" in chunk.content for chunk in active)

    v2_path = write_pdf(
        tmp_path / "v2.pdf",
        "The acceptance tolerance for the DBM layer density is 0.05% below the specified value.",
    )
    v2 = DocumentVersion(
        document_id=document.id,
        version_no=2,
        file_path=str(v2_path),
        sha256=sha(v2_path),
        status="queued",
    )
    session.add(v2)
    await session.flush()
    await session.commit()

    await index_version(session, v2.id)

    await session.refresh(document)
    assert document.current_version_id == v2.id

    active = list(
        (
            await session.scalars(
                select(Chunk).where(Chunk.document_id == document.id, Chunk.is_active.is_(True))
            )
        ).all()
    )
    assert active, "replacement left no active chunks"
    assert all(chunk.document_version_id == v2.id for chunk in active)
    assert any("0.05%" in chunk.content for chunk in active)

    # nothing from v1 may still answer a question
    old_active = [
        chunk
        for chunk in (
            await session.scalars(
                select(Chunk).where(Chunk.document_version_id == v1.id)
            )
        ).all()
        if chunk.is_active
    ]
    assert old_active == []

    version = await session.get(DocumentVersion, v1.id)
    assert version is not None and version.is_active is False


async def test_indexing_the_same_version_twice_is_idempotent(session, tmp_path):
    document = await _document(session)
    path = write_pdf(tmp_path / "v1.pdf", "A single sentence for the idempotency check.")
    version = DocumentVersion(
        document_id=document.id,
        version_no=1,
        file_path=str(path),
        sha256=sha(path),
        status="queued",
    )
    session.add(version)
    await session.flush()
    await session.commit()

    first = await index_version(session, version.id)
    ids_first = set(
        (
            await session.scalars(
                select(Chunk.id).where(Chunk.document_version_id == version.id)
            )
        ).all()
    )
    second = await index_version(session, version.id)
    ids_second = set(
        (
            await session.scalars(
                select(Chunk.id).where(Chunk.document_version_id == version.id)
            )
        ).all()
    )

    assert first == second
    assert ids_first == ids_second
