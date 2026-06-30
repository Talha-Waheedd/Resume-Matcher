"""
PDF text extraction using PyMuPDF.

Keeps Streamlit out of this module so parsing logic can be tested independently.
"""

from __future__ import annotations

import fitz

from src.text_cleaner import clean_text

MAX_FILE_SIZE_MB = 5
MIN_TEXT_LENGTH = 100


class PDFParserError(Exception):
    """Raised when a PDF cannot be parsed or appears to be scanned."""


def _extract_page_text(page: fitz.Page) -> str:
    """
    Extract text from a single page, sorting blocks for multi-column layouts.

    Args:
        page: PyMuPDF page object.

    Returns:
        Page text in approximate reading order.
    """
    blocks = page.get_text("blocks")
    if not blocks:
        return page.get_text("text")

    sorted_blocks = sorted(blocks, key=lambda b: (round(b[1], 1), round(b[0], 1)))
    parts: list[str] = []
    for block in sorted_blocks:
        if len(block) >= 5 and block[4].strip():
            parts.append(block[4].strip())
    return "\n".join(parts) if parts else page.get_text("text")


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Extract plain text from all pages of an uploaded PDF.

    Args:
        file_bytes: Raw bytes of the PDF file.

    Returns:
        Cleaned text extracted from the document.

    Raises:
        PDFParserError: If the file is invalid, empty, or appears scanned.
    """
    if not file_bytes:
        raise PDFParserError("The uploaded file is empty.")

    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise PDFParserError(f"File must be under {MAX_FILE_SIZE_MB} MB.")

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFParserError("Invalid or corrupt PDF file.") from exc

    try:
        if doc.page_count == 0:
            raise PDFParserError("The PDF contains no pages.")

        pages = [_extract_page_text(page) for page in doc]
        raw = "\n".join(pages)
    finally:
        doc.close()

    cleaned = clean_text(raw)
    if len(cleaned.strip()) < MIN_TEXT_LENGTH:
        raise PDFParserError(
            "This PDF appears scanned or image-based. "
            "Please upload a text-based PDF."
        )
    return cleaned


def validate_file_size(size_bytes: int) -> bool:
    """
    Check whether an uploaded file is within the allowed size limit.

    Args:
        size_bytes: File size in bytes.

    Returns:
        True if the file is within the limit, False otherwise.
    """
    return size_bytes <= MAX_FILE_SIZE_MB * 1024 * 1024
