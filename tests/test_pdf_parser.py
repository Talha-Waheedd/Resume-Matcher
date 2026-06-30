"""Tests for PDF text extraction."""

from __future__ import annotations

import fitz
import pytest

from src.pdf_parser import (
    MAX_FILE_SIZE_MB,
    PDFParserError,
    extract_text_from_pdf,
    validate_file_size,
)


def _make_pdf(text: str) -> bytes:
    """Create a minimal in-memory PDF with the given text."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


SAMPLE_TEXT = (
    "Senior Python Developer\n\n"
    "SKILLS\nPython, SQL, Docker, AWS, Git, REST API, Agile, pytest, Streamlit\n\n"
    "EXPERIENCE\nSoftware Engineer at TechCorp | 2020 – Present\n"
    "Built ETL pipelines using Python and Pandas.\n\n"
    "EDUCATION\nBachelor of Science in Computer Science | 2018"
)


def test_extract_text_from_valid_pdf():
    pdf_bytes = _make_pdf(SAMPLE_TEXT)
    result = extract_text_from_pdf(pdf_bytes)
    assert "Python" in result
    assert "Docker" in result


def test_extract_text_rejects_empty_pdf():
    doc = fitz.open()
    doc.new_page()
    pdf_bytes = doc.tobytes()
    doc.close()
    with pytest.raises(PDFParserError, match="scanned"):
        extract_text_from_pdf(pdf_bytes)


def test_extract_text_rejects_oversized_file():
    oversized = b"x" * (MAX_FILE_SIZE_MB * 1024 * 1024 + 1)
    with pytest.raises(PDFParserError, match="under"):
        extract_text_from_pdf(oversized)


def test_validate_file_size():
    assert validate_file_size(1024) is True
    assert validate_file_size(MAX_FILE_SIZE_MB * 1024 * 1024 + 1) is False


def test_extract_text_rejects_invalid_bytes():
    with pytest.raises(PDFParserError, match="Invalid"):
        extract_text_from_pdf(b"not a pdf")
