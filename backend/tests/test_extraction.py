"""Extraction against real, tiny PDFs."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.ingestion.extract import extract_pdf


def write_pdf(path: Path, pages: list[str]) -> Path:
    pdf = canvas.Canvas(str(path), pagesize=A4)
    for text in pages:
        pdf.setFont("Helvetica", 11)
        pdf.drawString(60, 760, text)
        pdf.drawString(60, 740, "The Contractor shall comply with this provision in full.")
        pdf.showPage()
    pdf.save()
    return path


def test_page_numbers_are_one_based_and_ordered(tmp_path: Path):
    pdf = write_pdf(
        tmp_path / "three.pdf",
        ["First page heading", "Second page heading", "Third page heading"],
    )
    extracted = extract_pdf(pdf)

    assert extracted.page_count == 3
    pages = sorted({b.page for b in extracted.blocks})
    assert pages == [1, 2, 3]
    assert "First page heading" in extracted.blocks[0].text


def test_clause_number_is_captured(tmp_path: Path):
    pdf = write_pdf(tmp_path / "clause.pdf", ["4.12.3 Liquidated damages rate"])
    extracted = extract_pdf(pdf)
    assert any(b.clause_no == "4.12.3" for b in extracted.blocks)


def test_table_is_detected_and_kept_whole(tmp_path: Path):
    pdf = canvas.Canvas(str(tmp_path / "table.pdf"), pagesize=A4)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(60, 780, "Table 4.2 Test frequency per layer")

    x0, y0 = 60, 700
    col_w = [110, 130, 130]
    rows = [
        ["Layer", "Test", "Frequency"],
        ["WMM", "Density", "1 per 250 m3"],
        ["DBM", "Density", "1 per 100 m3"],
    ]
    row_h = 20
    y = y0 + row_h * len(rows)
    for row in rows:
        x = x0
        y -= row_h
        for index, cell in enumerate(row):
            pdf.rect(x, y, col_w[index], row_h, stroke=1, fill=0)
            pdf.drawString(x + 3, y + 6, cell)
            x += col_w[index]
    pdf.showPage()
    pdf.save()

    extracted = extract_pdf(tmp_path / "table.pdf")
    tables = [b for b in extracted.blocks if b.kind == "table"]
    assert tables, "PyMuPDF did not detect the ruled table"
    table = tables[0].table
    assert table["headers"][0] == "Layer"
    assert any(row[0] == "DBM" for row in table["rows"])


def test_scan_without_text_layer_is_ocred(tmp_path: Path):
    if shutil.which("tesseract") is None:
        pytest.skip("tesseract binary not installed")
    pytest.importorskip("pytesseract")

    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 40)
    except OSError:  # pragma: no cover
        font = ImageFont.load_default()
    draw.text((110, 200), "Trial patch shall be laid over 100 m length", fill="black", font=font)

    png = tmp_path / "scan.png"
    image.save(png)

    pdf_path = tmp_path / "scan.pdf"
    pdf = canvas.Canvas(str(pdf_path), pagesize=A4)
    pdf.drawImage(str(png), 0, 0, width=A4[0], height=A4[1])
    pdf.showPage()
    pdf.save()

    extracted = extract_pdf(pdf_path)
    assert 1 in extracted.ocr_pages
    assert any(b.kind == "ocr" and "Trial patch" in b.text for b in extracted.blocks)
