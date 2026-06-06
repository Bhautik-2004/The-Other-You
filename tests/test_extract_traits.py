from __future__ import annotations

from types import SimpleNamespace

import pytest

from models.client import ModelClient
from models.schemas import Trait


SAMPLE_TEXT = "I am curious. I am bold. I am restless."


def _client_returning(raw: str) -> ModelClient:
    client = ModelClient(endpoint_url="")
    client.generate_text = lambda prompt, mode, params=None: raw
    return client


def test_parses_valid_json_payload():
    raw = (
        '{"traits":['
        '{"name":"curious","evidence":"asks many questions","confidence":"high"},'
        '{"name":"bold","evidence":"takes risks","confidence":"medium"},'
        '{"name":"restless","evidence":"always searching","confidence":"low"}'
        ']}'
    )
    client = _client_returning(raw)
    traits = client.extract_traits(SAMPLE_TEXT)

    assert len(traits) == 3
    assert all(isinstance(t, Trait) for t in traits)
    assert [t.name for t in traits] == ["curious", "bold", "restless"]
    assert [t.evidence for t in traits] == [
        "asks many questions",
        "takes risks",
        "always searching",
    ]
    for trait in traits:
        assert trait.inversion
        assert trait.inversion != trait.name


def test_parses_fenced_json_payload():
    raw = (
        "```json\n"
        '{"traits":[{"name":"careful","evidence":"looks before leaping","confidence":"high"}]}\n'
        "```"
    )
    client = _client_returning(raw)
    traits = client.extract_traits(SAMPLE_TEXT)

    assert len(traits) == 1
    assert traits[0].name == "careful"
    assert traits[0].evidence == "looks before leaping"
    assert traits[0].inversion == "reckless"


def test_parses_json_embedded_in_prose():
    raw = (
        "Here you go:\n"
        '{"traits":[{"name":"optimistic","evidence":"sees the bright side","confidence":"high"}]}\n'
        "Anything else?"
    )
    client = _client_returning(raw)
    traits = client.extract_traits(SAMPLE_TEXT)

    assert len(traits) == 1
    assert traits[0].name == "optimistic"
    assert traits[0].inversion == "grimly realistic"


def test_tolerates_missing_optional_fields():
    raw = '{"traits":[{"name":"patient"},{"name":"logical","evidence":"reasons through problems"}]}'
    client = _client_returning(raw)
    traits = client.extract_traits(SAMPLE_TEXT)

    assert len(traits) == 2
    assert traits[0].name == "patient"
    assert traits[0].evidence == ""
    assert traits[1].name == "logical"
    assert traits[1].evidence == "reasons through problems"


def test_skips_entries_with_missing_name():
    raw = (
        '{"traits":['
        '{"evidence":"no name here"},'
        '{"name":"","evidence":"blank name"},'
        '{"name":"organized","evidence":"keeps lists","confidence":"high"}'
        ']}'
    )
    client = _client_returning(raw)
    traits = client.extract_traits(SAMPLE_TEXT)

    assert len(traits) == 1
    assert traits[0].name == "organized"


def test_caps_at_five_traits():
    raw = (
        '{"traits":['
        '{"name":"a"},{"name":"b"},{"name":"c"},'
        '{"name":"d"},{"name":"e"},{"name":"f"},{"name":"g"}'
        ']}'
    )
    client = _client_returning(raw)
    traits = client.extract_traits(SAMPLE_TEXT)

    assert len(traits) == 5
    assert [t.name for t in traits] == ["a", "b", "c", "d", "e"]


def test_falls_back_on_malformed_json():
    client = _client_returning("this is not json at all")
    traits = client.extract_traits("alpha beta gamma delta epsilon")

    assert len(traits) >= 1
    assert all(isinstance(t, Trait) for t in traits)
    for trait in traits:
        assert trait.inversion


def test_falls_back_on_missing_traits_key():
    client = _client_returning('{"something_else": []}')
    traits = client.extract_traits(SAMPLE_TEXT)

    assert traits, "fallback should still produce at least one trait"


def test_falls_back_on_empty_traits_array():
    client = _client_returning('{"traits": []}')
    traits = client.extract_traits(SAMPLE_TEXT)

    assert traits, "empty traits array should trigger fallback"


def test_falls_back_on_non_list_traits():
    client = _client_returning('{"traits": "not a list"}')
    traits = client.extract_traits(SAMPLE_TEXT)

    assert traits, "non-list traits should trigger fallback"


def test_local_fallback_returns_three_traits():
    client = ModelClient(endpoint_url="")
    traits = client.extract_traits(SAMPLE_TEXT)

    assert len(traits) == 3
    assert [t.name for t in traits] == ["curious", "self-aware", "restless"]
    for trait in traits:
        assert trait.evidence
        assert trait.inversion
