"""PDF -> ordered page blocks, with page numbers, clause numbers, bboxes and
tables preserved."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF

from app.core.logging import get_logger
from app.domain.text import detect_clause_number, normalize_ws
from app.ingestion.ocr import ocr_page
from app.ingestion.tables import build_table, to_markdown

log = get_logger(__name__)


@dataclass
class PageBlock:
    page: int
    kind: str  # text | table | ocr
    text: str
    bbox: dict[str, Any] | None = None
    clause_no: str | None = None
    table: dict[str, Any] | None = None


@dataclass
class ExtractedDocument:
    page_count: int
    blocks: list[PageBlock] = field(default_factory=list)
    ocr_pages: list[int] = field(default_factory=list)


def _bbox(page, rects: list[list[float]]) -> dict[str, Any]:
    return {
        "page": page.number + 1,
        "rotate": page.rotation,
        "w": page.rect.width,
        "h": page.rect.height,
        "rects": rects,
    }


def _text_blocks(page, table_rects: list[fitz.Rect]) -> list[tuple[float, PageBlock]]:
    out: list[tuple[float, PageBlock]] = []
    data = page.get_text("dict")
    for block in data.get("blocks", []):
        if block.get("type") != 0:
            continue
        rect = fitz.Rect(block["bbox"])
        if any(rect.intersects(tr) for tr in table_rects):
            continue
        lines: list[str] = []
        for line in block.get("lines", []):
            spans = [s.get("text", "") for s in line.get("spans", [])]
            joined = normalize_ws("".join(spans))
            if joined:
                lines.append(joined)
        if not lines:
            continue
        text = "\n".join(lines)
        out.append(
            (
                rect.y0,
                PageBlock(
                    page=page.number + 1,
                    kind="text",
                    text=text,
                    bbox=_bbox(page, [list(rect)]),
                    clause_no=detect_clause_number(lines[0]),
                ),
            )
        )
    return out


def _table_blocks(page) -> tuple[list[tuple[float, PageBlock]], list[fitz.Rect]]:
    out: list[tuple[float, PageBlock]] = []
    rects: list[fitz.Rect] = []
    try:
        finder = page.find_tables()
    except Exception as exc:  # noqa: BLE001 - a broken table must not fail the page
        log.warning("table_detection_failed", page=page.number + 1, error=str(exc))
        return out, rects

    for table in getattr(finder, "tables", []):
        try:
            rows = table.extract()
        except Exception as exc:  # noqa: BLE001
            log.warning("table_extract_failed", page=page.number + 1, error=str(exc))
            continue
        payload = build_table(rows)
        if payload["n_rows"] == 0:
            continue
        rect = fitz.Rect(table.bbox)
        rects.append(rect)
        out.append(
            (
                rect.y0,
                PageBlock(
                    page=page.number + 1,
                    kind="table",
                    text=to_markdown(payload),
                    bbox=_bbox(page, [list(rect)]),
                    clause_no=None,
                    table=payload,
                ),
            )
        )
    return out, rects


def extract_pdf(path: str | Path) -> ExtractedDocument:
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    doc = fitz.open(file_path)
    if doc.is_encrypted and not doc.authenticate(""):
        raise ValueError("PDF is encrypted and cannot be opened")

    result = ExtractedDocument(page_count=doc.page_count)

    for page in doc:
        table_blocks, table_rects = _table_blocks(page)
        text_blocks = _text_blocks(page, table_rects)
        page_blocks = sorted(table_blocks + text_blocks, key=lambda item: item[0])
        blocks = [block for _, block in page_blocks]

        page_chars = len("".join(b.text for b in blocks if b.kind == "text"))
        if page_chars < 40 and not any(b.kind == "table" for b in blocks):
            ocr_text = ocr_page(page)
            if ocr_text:
                result.ocr_pages.append(page.number + 1)
                blocks = [
                    PageBlock(
                        page=page.number + 1,
                        kind="ocr",
                        text=ocr_text,
                        bbox=_bbox(page, [list(page.rect)]),
                        clause_no=detect_clause_number(ocr_text.splitlines()[0])
                        if ocr_text.splitlines()
                        else None,
                    )
                ]

        result.blocks.extend(blocks)

    doc.close()
    return result
