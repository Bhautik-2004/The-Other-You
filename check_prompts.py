"""Check what prompts are being generated"""
from __future__ import annotations

from prompts import build_debate_turn_prompt


print("Round 1 FOR prompt:")
print("=" * 60)
print(build_debate_turn_prompt(
    topic="Cities are better than villages",
    side="for",
    persona="idealist strategist",
    round_index=1,
    max_rounds=5,
    aggression=6,
    rigor=7,
    length=80,
    previous_opponent_text=None,
    previous_own_text=None,
))
print()

print("Round 1 AGAINST prompt:")
print("=" * 60)
print(build_debate_turn_prompt(
    topic="Cities are better than villages",
    side="against",
    persona="skeptical engineer",
    round_index=1,
    max_rounds=5,
    aggression=6,
    rigor=7,
    length=80,
    previous_opponent_text="Cities are engines of progress, driving advancements in technology, arts, and social justice.",
    previous_own_text=None,
))
