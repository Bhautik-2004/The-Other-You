from __future__ import annotations

from .text import split_sentences


def ensure_nonempty(text: str, field_name: str) -> str:
    cleaned = text.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty.")
    return cleaned


def ensure_three_sentences(text: str) -> list[str]:
    sentences = split_sentences(text)
    if len(sentences) != 3:
        raise ValueError("Please write exactly three sentences.")
    return sentences

