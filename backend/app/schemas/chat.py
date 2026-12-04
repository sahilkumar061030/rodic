from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = None
    as_on: date | None = None


class CitationOut(BaseModel):
    chunk_id: str
    document_id: str
    title: str
    page: int
    clause_no: str | None = None
    excerpt: str
    bbox: dict[str, Any] | None = None


class StatementOut(BaseModel):
    index: int
    text: str
    citations: list[CitationOut]


class AmendmentOut(BaseModel):
    target_clause_no: str
    change_type: str
    circular_title: str
    circular_document_id: str
    circular_page: int
    effective_date: date
    old_text: str
    new_text: str
    summary: str


class ChatMeta(BaseModel):
    conversation_id: str
    message_id: str
    as_on: date
    variant: str
    provider: str
    model: str


class ChatDone(BaseModel):
    latency_ms: int
    tokens_in: int
    tokens_out: int
    cost_usd: float
    dropped_statements: int
    not_found: bool
    degraded: bool


class FeedbackIn(BaseModel):
    message_id: str
    rating: Literal["up", "down"]
    comment: str | None = Field(default=None, max_length=2000)


class FeedbackOut(BaseModel):
    id: str
    message_id: str
    user_email: str
    user_name: str
    rating: str
    comment: str | None
    answer_preview: str
    created_at: Any


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations: list[CitationOut] = []
    not_found: bool = False
    dropped_statements: int = 0
    created_at: Any


class ConversationOut(BaseModel):
    id: str
    title: str
    as_on: date | None
    messages: list[MessageOut] = []
