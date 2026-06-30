"""
spaCy NLP processing for entity extraction and text analysis.

Keeps Streamlit out of this module so NLP logic can be tested independently.
"""

from __future__ import annotations

from typing import Any

_nlp: Any = None


def get_nlp():
    """
    Load and cache the spaCy English model (singleton for non-Streamlit use).

    Returns:
        Loaded spaCy Language pipeline.
    """
    global _nlp
    if _nlp is None:
        import spacy

        _nlp = spacy.load("en_core_web_sm")
    return _nlp


def set_nlp(model: Any) -> None:
    """
    Inject a spaCy model instance (used when Streamlit caches the model).

    Args:
        model: Pre-loaded spaCy Language pipeline.
    """
    global _nlp
    _nlp = model


def process_text(text: str, nlp=None):
    """
    Run spaCy NLP pipeline on text with a length guard.

    Args:
        text: Input text to process.
        nlp: Optional pre-loaded spaCy model; uses get_nlp() if None.

    Returns:
        spaCy Doc object with tokens and entities.
    """
    pipeline = nlp if nlp is not None else get_nlp()
    return pipeline(text[:1_000_000])


def extract_entities(doc) -> dict[str, list[str]]:
    """
    Extract named entities grouped by spaCy label.

    Args:
        doc: Processed spaCy Doc.

    Returns:
        Dict mapping entity label to list of unique entity texts.
    """
    entities: dict[str, list[str]] = {}
    for ent in doc.ents:
        entities.setdefault(ent.label_, []).append(ent.text)
    return entities


def extract_noun_chunks(doc, min_words: int = 2) -> list[str]:
    """
    Extract multi-word noun phrases as candidate skill phrases.

    Args:
        doc: Processed spaCy Doc.
        min_words: Minimum token count for a noun chunk.

    Returns:
        List of noun chunk strings.
    """
    chunks: list[str] = []
    for chunk in doc.noun_chunks:
        text = chunk.text.strip().lower()
        if len(text.split()) >= min_words and len(text) > 4:
            chunks.append(text)
    return chunks
