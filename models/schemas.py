from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class ResultMetadata(BaseModel):
    latency_ms: int = 0
    prompt_lengths: dict[str, int] = Field(default_factory=dict)
    output_lengths: dict[str, int] = Field(default_factory=dict)
    mode: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SideResult(BaseModel):
    persona: str
    stance: str
    content: str


class DebateTurn(BaseModel):
    round_index: int
    speaker: str
    persona: str
    content: str
    responded_to: str | None = None


class DebateResult(BaseModel):
    topic: str
    for_side: SideResult
    against_side: SideResult
    judge_summary: str
    transcript: list[DebateTurn] = Field(default_factory=list)
    max_rounds: int = 1
    metadata: ResultMetadata = Field(default_factory=ResultMetadata)


class Trait(BaseModel):
    name: str
    evidence: str
    inversion: str


class AdvisorResult(BaseModel):
    name: str
    advice: str


class MirrorChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str
    is_bad_advisor: bool = False


class MirrorSession(BaseModel):
    persona: str = ""
    history: list[MirrorChatMessage] = Field(default_factory=list)
    is_bad_advisor: bool = False
    is_ended: bool = False
    summary: str = ""
    traits: list[Trait] = Field(default_factory=list)


class MirrorResult(BaseModel):
    original_text: str = ""
    traits: list[Trait] = Field(default_factory=list)
    inverted_profile: str = ""
    alter_ego: str = ""
    advisors: list[AdvisorResult] = Field(default_factory=list)
    reflection: str = ""
    history: list[MirrorChatMessage] = Field(default_factory=list)
    summary: str = ""
    is_ended: bool = False
    metadata: ResultMetadata = Field(default_factory=ResultMetadata)
