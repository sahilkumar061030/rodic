"""OCR for pages with no text layer. Tesseract, English, 300 dpi."""

from __future__ import annotations

from io import BytesIO

from app.core.logging import get_logger

log = get_logger(__name__)

MIN_TEXT_CHARS = 40


def has_text_layer(text: str) -> bool:
    return len("".join(text.split())) >= MIN_TEXT_CHARS


def ocr_page(page) -> str:  # pragma: no cover - requires tesseract binary
    """Render the page and OCR it. Returns "" when OCR is unavailable."""
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        log.warning("ocr_unavailable", reason="pytesseract or Pillow missing")
        return ""

    try:
        pixmap = page.get_pixmap(dpi=300)
        image = Image.open(BytesIO(pixmap.tobytes("png")))
        return (pytesseract.image_to_string(image, lang="eng") or "").strip()
    except Exception as exc:  # noqa: BLE001 - OCR failure must not kill the job
        log.warning("ocr_failed", page=page.number + 1, error=str(exc))
        return ""
