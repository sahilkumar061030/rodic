from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.document import AUTHORITY, DOC_TYPES


class VersionOut(BaseModel):
    id: str
    version_no: int
    is_active: bool
    status: str
    failure_reason: str | None = None
    sha256: str
    page_count: int
    chunk_count: int
    uploaded_at: datetime
    indexed_at: datetime | None = None


class DocumentOut(BaseModel):
    id: str
    title: str
    doc_type: str
    authority: int
    issue_date: date
    effective_date: date
    package_scope: str | None = None
    package_code: str | None = None
    status: str
    status_reason: str | None = None
    current_version_id: str | None = None
    current_version: VersionOut | None = None
    created_at: datetime


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=300)
    package_scope: str | None = None  # package id, or empty string for all
    effective_date: date | None = None
    issue_date: date | None = None


class AmendmentIn(BaseModel):
    target_document_id: str
    target_clause_no: str | None = None
    change_type: str = "modify"
    change_summary: str = ""
    old_text: str = ""
    new_text: str = ""


class ReplaceResult(BaseModel):
    document_id: str
    version_id: str
    version_no: int
    status: str


class ArticleRef(BaseModel):
    """One passage returned to the client, always rendered from the database."""

    chunk_id: str
    document_id: str
    title: str
    page: int
    clause_no: str | None = None
    excerpt: str
    chunk_type: str = "text"
    bbox: dict[str, Any] | None = None
    score: float | None = None


class DocTypesOut(BaseModel):
    doc_types: list[str] = list(DOC_TYPES)
    authority: dict[str, int] = AUTHORITY
