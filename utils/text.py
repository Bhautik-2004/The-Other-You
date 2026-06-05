from __future__ import annotations

import re


INVERSION_MAP = {
    "organized": "chaotic",
    "chaotic": "unnervingly organized",
    "shy": "dramatic",
    "bold": "careful",
    "careful": "reckless",
    "serious": "playfully unserious",
    "optimistic": "grimly realistic",
    "patient": "restlessly impatient",
    "logical": "wildly intuitive",
    "private": "compulsively candid",
    "soft": "hard-edged",
    "ambitious": "delighted by detours",
}


def safe_excerpt(text: str, limit: int = 240) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1].rstrip() + "..."
    return escape(cleaned[: limit - 1].rstrip()) + "…"


def format_lines(lines: list[str]) -> str:
    return "\n".join(line.strip() for line in lines if line.strip())


def split_sentences(text: str) -> list[str]:
    parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]
    return parts


def count_sentences(text: str) -> int:
    return len(split_sentences(text))


def invert_trait_label(label: str) -> str:
    normalized = label.strip().lower()
    for source, target in INVERSION_MAP.items():
        if source in normalized:
            return target
    if normalized.endswith("ist"):
        return f"anti-{normalized}"
    if normalized.endswith("ive"):
        return normalized[:-3] + "disruptive"
    return f"not-{normalized}" if normalized else "mysterious"
