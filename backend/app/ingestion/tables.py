"""Table extraction. A table is one chunk, rendered as markdown *and* JSON."""

from __future__ import annotations

from typing import Any

from app.domain.text import collapse


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return collapse(value)
    return str(value)


def build_table(rows: list[list[Any]]) -> dict[str, Any]:
    cleaned = [[_cell(c) for c in row] for row in rows if row is not None]
    cleaned = [row for row in cleaned if any(cell for cell in row)]
    if not cleaned:
        return {"headers": [], "rows": [], "n_rows": 0, "n_cols": 0}

    width = max(len(row) for row in cleaned)
    cleaned = [row + [""] * (width - len(row)) for row in cleaned]
    headers = cleaned[0]
    body = cleaned[1:]
    return {
        "headers": headers,
        "rows": body,
        "n_rows": len(body),
        "n_cols": width,
    }


def to_markdown(table: dict[str, Any]) -> str:
    headers = table.get("headers") or []
    rows = table.get("rows") or []
    if not headers:
        return ""
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def table_search_text(table: dict[str, Any]) -> str:
    """Flat text used for keyword search and for the embedding of a table chunk.

    Every row is prefixed with its header so "DBM" and "test frequency" are both
    present in the same string, which is what makes a table question work.
    """
    headers = table.get("headers") or []
    parts: list[str] = []
    for row in table.get("rows") or []:
        cells = []
        for index, value in enumerate(row):
            header = headers[index] if index < len(headers) else ""
            cells.append(f"{header}: {value}" if header else value)
        parts.append("; ".join(c for c in cells if c))
    return "\n".join(parts)
