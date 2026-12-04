from __future__ import annotations

import mimetypes
import uuid
from datetime import date

from fastapi import APIRouter, Depends, File, Form, Header, Query, Request, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_admin, get_current_user, get_user_for_file
from app.core.db import get_session
from app.domain.access import scope_for
from app.models.user import User
from app.schemas.document import (
    DocumentOut,
    DocumentUpdate,
    ReplaceResult,
    VersionOut,
)
from app.services import audit_service, document_service

router = APIRouter()
CHUNK = 1024 * 64


async def _resolve_package(session: AsyncSession, value: str | None) -> uuid.UUID | None:
    """Accept either a package UUID or its code (`PKG-1`) from the upload form."""
    if not value:
        return None
    from sqlalchemy import select

    from app.core.errors import AppError
    from app.models.user import Package

    try:
        return uuid.UUID(value)
    except ValueError:
        pass

    package = await session.scalar(select(Package).where(Package.code == value))
    if package is None:
        raise AppError("unknown_package", f"No package with code {value!r}")
    return package.id


def _version_out(version) -> VersionOut | None:
    if version is None:
        return None
    return VersionOut(
        id=str(version.id),
        version_no=version.version_no,
        is_active=version.is_active,
        status=version.status,
        failure_reason=version.failure_reason,
        sha256=version.sha256,
        page_count=version.page_count,
        chunk_count=version.chunk_count,
        uploaded_at=version.uploaded_at,
        indexed_at=version.indexed_at,
    )


async def _document_out(session: AsyncSession, document) -> DocumentOut:
    from app.models.document import DocumentVersion

    version = (
        await session.get(DocumentVersion, document.current_version_id)
        if document.current_version_id
        else None
    )
    package_code = None
    if document.package_scope:
        from app.models.user import Package

        package = await session.get(Package, document.package_scope)
        package_code = package.code if package else None

    return DocumentOut(
        id=str(document.id),
        title=document.title,
        doc_type=document.doc_type,
        authority=document.authority,
        issue_date=document.issue_date,
        effective_date=document.effective_date,
        package_scope=str(document.package_scope) if document.package_scope else None,
        package_code=package_code,
        status=document.status,
        status_reason=document.status_reason,
        current_version_id=str(document.current_version_id)
        if document.current_version_id
        else None,
        current_version=_version_out(version),
        created_at=document.created_at,
    )


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    status: str | None = Query(default=None),
    doc_type: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[DocumentOut]:
    scope = await scope_for(session, user)
    documents = await document_service.list_documents(
        session, scope, status=status, doc_type=doc_type
    )
    return [await _document_out(session, d) for d in documents]


@router.post("", response_model=DocumentOut, status_code=201)
async def upload_document(
    request: Request,
    title: str = Form(..., min_length=3, max_length=300),
    doc_type: str = Form(...),
    issue_date: date = Form(...),
    effective_date: date = Form(...),
    package_scope: str | None = Form(default=None),
    file: UploadFile = File(...),
    amendment_target: str | None = Form(default=None),
    amendment_clause: str | None = Form(default=None),
    amendment_summary: str = Form(default=""),
    amendment_old: str = Form(default=""),
    amendment_new: str = Form(default=""),
    admin: User = Depends(get_admin),
    session: AsyncSession = Depends(get_session),
) -> DocumentOut:
    data = await file.read()
    scope_id = await _resolve_package(session, package_scope)

    document = await document_service.create_document(
        session,
        admin,
        title=title,
        doc_type=doc_type,
        issue_date=issue_date,
        effective_date=effective_date,
        package_scope=scope_id,
        data=data,
    )

    if amendment_target:
        from app.models.amendment import Amendment

        session.add(
            Amendment(
                circular_document_id=document.id,
                target_document_id=uuid.UUID(amendment_target),
                target_clause_no=amendment_clause or None,
                change_type="modify",
                effective_date=effective_date,
                change_summary=amendment_summary,
                old_text=amendment_old,
                new_text=amendment_new,
            )
        )
        await session.commit()

    await audit_service.record(
        session,
        actor_id=admin.id,
        action="document.upload",
        entity="document",
        entity_id=document.id,
        new_value={"title": title, "doc_type": doc_type},
    )
    await session.commit()

    await session.refresh(document)
    return await _document_out(session, document)


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> DocumentOut:
    scope = await scope_for(session, user)
    document = await document_service.get_document(session, document_id, scope)
    return await _document_out(session, document)


@router.patch("/{document_id}", response_model=DocumentOut)
async def update_document(
    document_id: uuid.UUID,
    payload: DocumentUpdate,
    admin: User = Depends(get_admin),
    session: AsyncSession = Depends(get_session),
) -> DocumentOut:
    from sqlalchemy import update

    from app.models.chunk import Chunk

    document = await document_service.get_document(
        session, document_id, await scope_for(session, admin)
    )
    before = {
        "title": document.title,
        "package_scope": str(document.package_scope) if document.package_scope else None,
        "effective_date": document.effective_date.isoformat(),
        "issue_date": document.issue_date.isoformat(),
    }

    if payload.title:
        document.title = payload.title
    if payload.issue_date:
        document.issue_date = payload.issue_date
    if payload.effective_date:
        document.effective_date = payload.effective_date
    if payload.package_scope is not None:
        document.package_scope = (
            uuid.UUID(payload.package_scope) if payload.package_scope else None
        )

    # keep the denormalised chunk columns in step with the document
    await session.execute(
        update(Chunk)
        .where(Chunk.document_id == document.id)
        .values(
            package_scope=document.package_scope,
            effective_date=document.effective_date,
        )
    )
    await audit_service.record(
        session,
        actor_id=admin.id,
        action="document.update",
        entity="document",
        entity_id=document.id,
        old_value=before,
        new_value={
            "title": document.title,
            "package_scope": str(document.package_scope)
            if document.package_scope
            else None,
            "effective_date": document.effective_date.isoformat(),
            "issue_date": document.issue_date.isoformat(),
        },
    )
    await session.commit()
    await session.refresh(document)
    return await _document_out(session, document)


@router.get("/{document_id}/versions", response_model=list[VersionOut])
async def list_versions(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[VersionOut]:
    scope = await scope_for(session, user)
    await document_service.get_document(session, document_id, scope)
    versions = await document_service.versions_for(session, document_id)
    return [v for v in (_version_out(x) for x in versions) if v is not None]


@router.post("/{document_id}/replace", response_model=ReplaceResult, status_code=202)
async def replace_document(
    document_id: uuid.UUID,
    file: UploadFile = File(...),
    admin: User = Depends(get_admin),
    session: AsyncSession = Depends(get_session),
) -> ReplaceResult:
    data = await file.read()
    version = await document_service.replace_document(session, document_id, data)
    await audit_service.record(
        session,
        actor_id=admin.id,
        action="document.replace",
        entity="document",
        entity_id=document_id,
        new_value={"version_no": version.version_no},
    )
    await session.commit()
    return ReplaceResult(
        document_id=str(document_id),
        version_id=str(version.id),
        version_no=version.version_no,
        status=version.status,
    )


@router.get("/{document_id}/file")
async def download_document(
    document_id: uuid.UUID,
    request: Request,
    version_id: str | None = Query(default=None),
    range_header: str | None = Header(default=None, alias="Range"),
    user: User = Depends(get_user_for_file),
    session: AsyncSession = Depends(get_session),
):
    """Serve the PDF with Range support. Access is checked before the first byte."""
    scope = await scope_for(session, user)
    path, _version = await document_service.file_for(
        session,
        document_id,
        scope,
        uuid.UUID(version_id) if version_id else None,
    )

    size = path.stat().st_size
    media_type = mimetypes.guess_type(path.name)[0] or "application/pdf"
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "private, max-age=0"}

    if range_header and range_header.startswith("bytes="):
        raw = range_header.split("=", 1)[1].split(",")[0]
        start_s, _, end_s = raw.partition("-")
        try:
            start = int(start_s) if start_s else 0
            end = int(end_s) if end_s else size - 1
        except ValueError:
            start, end = 0, size - 1
        start = max(0, start)
        end = min(end, size - 1)
        if start > end:
            return Response(status_code=416, headers={"Content-Range": f"bytes */{size}"})
        length = end - start + 1

        async def stream_range():
            with path.open("rb") as handle:
                handle.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = handle.read(min(CHUNK, remaining))
                    if not chunk:
                        break
                    remaining -= len(chunk)
                    yield chunk

        return StreamingResponse(
            stream_range(),
            status_code=206,
            media_type=media_type,
            headers={
                **headers,
                "Content-Range": f"bytes {start}-{end}/{size}",
                "Content-Length": str(length),
            },
        )

    return FileResponse(path, media_type=media_type, headers=headers)
