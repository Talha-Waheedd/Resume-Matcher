"""
Text normalization for resume and job description matching.

Keeps Streamlit out of this module so cleaning logic can be tested independently.
"""

from __future__ import annotations

import re


def normalize_bullets(text: str) -> str:
    """Replace common bullet and dash variants with a standard hyphen."""
    return text.replace("•", "-").replace("–", "-").replace("—", "-")


def clean_text(text: str) -> str:
    """
    Clean extracted PDF or pasted text for display and downstream NLP.

    Collapses excessive whitespace, removes non-printable characters,
    and normalizes bullet characters.

    Args:
        text: Raw text from PDF extraction or user input.

    Returns:
        Cleaned text suitable for display and analysis.
    """
    if not text:
        return ""
    text = normalize_bullets(text)
    text = re.sub(r"[^\x20-\x7E\n]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def to_lowercase_copy(text: str) -> str:
    """
    Return a lowercased copy of text for case-insensitive matching.

    Args:
        text: Cleaned text.

    Returns:
        Lowercased string for regex and dictionary matching.
    """
    return text.lower()
