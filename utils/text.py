from __future__ import annotations

import json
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


_FENCE_PATTERN = re.compile(r"```(?:json|JSON)?\s*(.*?)\s*```", re.DOTALL)


def _strip_code_fences(text: str) -> str:
    match = _FENCE_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    return text.strip()


def _first_balanced_json_object(text: str) -> str | None:
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    in_string = False
    escape = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    return None


def extract_json_object(text: str) -> dict | None:
    """Return the first balanced JSON object found in `text`, or None on failure.

    Tolerates ```json ... ``` fences and surrounding prose. Returns None (instead
    of raising) so callers can fall back gracefully when the model wraps its
    output in commentary.
    """
    if not text:
        return None
    candidate = _strip_code_fences(text)
    snippet = _first_balanced_json_object(candidate)
    if snippet is None:
        return None
    try:
        parsed = json.loads(snippet)
    except (json.JSONDecodeError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None
