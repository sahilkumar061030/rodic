"""Amendment resolution as a pure rule: given amendment rows, what is in force
on a date, and what did it replace."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date

from app.models.amendment import Amendment


@dataclass
class AmendmentResolution:
    target_clause_no: str
    change_type: str
    circular_id: uuid.UUID
    circular_title: str
    circular_chunk_id: uuid.UUID | None
    circular_page: int
    effective_date: date
    old_text: str
    new_text: str
    summary: str
    chain: list[str] = field(default_factory=list)


def terminal_rows(rows: list[Amendment], as_on: date) -> list[Amendment]:
    """Rows in force on ``as_on`` that are not superseded by a later change.

    For each target clause keep the latest effective row; a row that a newer
    circular superseded is dropped, but its text is still reported in the chain
    so the answer can say what changed twice.
    """
    in_force = [r for r in rows if r.effective_date <= as_on]
    by_id = {r.id: r for r in in_force}
    # The rows that ARE superseded: those whose pointer lands on a row in force.
    superseded = {r.id for r in in_force if r.superseded_by in by_id}

    terminal: dict[tuple[uuid.UUID, str | None], Amendment] = {}
    for row in in_force:
        if row.id in superseded:
            continue
        key = (row.target_document_id, row.target_clause_no)
        current = terminal.get(key)
        if current is None or row.effective_date >= current.effective_date:
            terminal[key] = row
    return list(terminal.values())


def chain_titles(row: Amendment, by_id: dict[uuid.UUID, Amendment], max_len: int = 5) -> list[str]:
    """Walk backwards from a terminal row to the oldest change it replaced."""
    chain: list[str] = []
    cursor: Amendment | None = row
    while cursor is not None and len(chain) < max_len:
        chain.append(f"{cursor.change_summary or cursor.target_clause_no}")
        prev = next(
            (r for r in by_id.values() if r.superseded_by == cursor.id),
            None,
        )
        cursor = prev
    return chain
