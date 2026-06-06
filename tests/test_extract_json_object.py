from __future__ import annotations

from utils.text import extract_json_object


def test_extracts_plain_json():
    raw = '{"traits": [{"name": "curious", "evidence": "x", "confidence": "high"}]}'
    assert extract_json_object(raw) == {
        "traits": [{"name": "curious", "evidence": "x", "confidence": "high"}]
    }


def test_strips_json_code_fence():
    raw = '```json\n{"traits": [{"name": "bold", "evidence": "y", "confidence": "medium"}]}\n```'
    assert extract_json_object(raw) == {
        "traits": [{"name": "bold", "evidence": "y", "confidence": "medium"}]
    }


def test_strips_bare_code_fence():
    raw = "```\n{\"a\": 1}\n```"
    assert extract_json_object(raw) == {"a": 1}


def test_extracts_json_embedded_in_prose():
    raw = (
        "Sure, here is the JSON you asked for:\n"
        '{"traits": [{"name": "patient", "evidence": "waits", "confidence": "low"}]}\n'
        "Hope that helps!"
    )
    assert extract_json_object(raw) == {
        "traits": [{"name": "patient", "evidence": "waits", "confidence": "low"}]
    }


def test_handles_nested_objects():
    raw = '{"outer": {"inner": [1, 2, 3]}}'
    assert extract_json_object(raw) == {"outer": {"inner": [1, 2, 3]}}


def test_returns_none_for_malformed():
    assert extract_json_object("{not valid json") is None


def test_returns_none_for_missing_object():
    assert extract_json_object("no braces here at all") is None


def test_returns_none_for_empty_string():
    assert extract_json_object("") is None


def test_returns_none_for_non_object_root():
    assert extract_json_object("[1, 2, 3]") is None


def test_ignores_brace_inside_string():
    raw = '{"msg": "this { is inside a string}", "ok": true}'
    assert extract_json_object(raw) == {"msg": "this { is inside a string}", "ok": True}
