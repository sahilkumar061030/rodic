"""R7: package scoping is a SQL predicate inside every retrieval arm."""

from __future__ import annotations

import pytest

from app.core.errors import NotFound
from app.domain.access import scope_for
from app.domain.scored import RetrievalContext
from app.domain.variants.registry import get_variant
from app.retrieval.pipeline import retrieve
from app.services import document_service
from tests.factories import TODAY, make_chunk, make_document, make_package, make_user

RESTRICTED_TEXT = "The joint spacing for the DBM layer is fixed at 3.0 m for this package."


async def _corpus(session):
    pkg1 = await make_package(session, "PKG-1")
    pkg2 = await make_package(session, "PKG-2")

    engineer1 = await make_user(session, "engineer1@demo.com", "engineer", [pkg1])
    engineer2 = await make_user(session, "engineer2@demo.com", "engineer", [pkg2])
    head = await make_user(session, "headoffice@demo.com", "head_office")

    shared = await make_document(session, title="Technical Specification")
    restricted = await make_document(
        session,
        title="Site Minutes M-07 (Package 2)",
        doc_type="minutes",
        package_scope=pkg2.id,
    )

    # identical text in both documents: only the ACL can separate them
    await make_chunk(session, shared, RESTRICTED_TEXT, page=3)
    await make_chunk(session, restricted, RESTRICTED_TEXT, page=2)
    await session.commit()
    return pkg1, pkg2, engineer1, engineer2, head, shared, restricted


async def _retrieve(session, user, text: str):
    ctx = RetrievalContext(
        query=text,
        scope=await scope_for(session, user),
        as_on=TODAY,
        top_k=5,
        min_cosine=0.0,
    )
    return await retrieve(session, ctx, get_variant("A"))


async def test_engineer_cannot_retrieve_another_package(session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "min_cosine", 0.0)
    _, _, engineer1, _, _, shared, restricted = await _corpus(session)

    result = await _retrieve(session, engineer1, RESTRICTED_TEXT)
    documents = {chunk.document_id for chunk in result.chunks}

    assert restricted.id not in documents
    assert shared.id in documents
    restricted_chunks = [c for c in result.chunks if c.document_id == restricted.id]
    assert restricted_chunks == [], "a restricted chunk reached the authorised set"


async def test_engineer_sees_their_own_package(session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "min_cosine", 0.0)
    _, _, _, engineer2, _, _, restricted = await _corpus(session)

    result = await _retrieve(session, engineer2, RESTRICTED_TEXT)
    assert restricted.id in {chunk.document_id for chunk in result.chunks}


async def test_head_office_sees_everything(session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "min_cosine", 0.0)
    _, _, _, _, head, shared, restricted = await _corpus(session)

    result = await _retrieve(session, head, RESTRICTED_TEXT)
    documents = {chunk.document_id for chunk in result.chunks}
    assert {shared.id, restricted.id} <= documents


async def test_restricted_document_is_404_not_403(session):
    _, _, engineer1, _, _, _, restricted = await _corpus(session)
    scope = await scope_for(session, engineer1)

    with pytest.raises(NotFound):
        await document_service.get_document(session, restricted.id, scope)

    # a document that genuinely does not exist raises the identical error
    import uuid

    with pytest.raises(NotFound) as missing:
        await document_service.get_document(session, uuid.uuid4(), scope)

    assert str(missing.value) == "Document not found"


async def test_restricted_file_is_not_served(session):
    _, _, engineer1, _, _, _, restricted = await _corpus(session)
    scope = await scope_for(session, engineer1)

    with pytest.raises(NotFound):
        await document_service.file_for(session, restricted.id, scope)
