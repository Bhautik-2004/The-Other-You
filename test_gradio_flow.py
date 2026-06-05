"""Test the exact Gradio flow for debate streaming"""
from __future__ import annotations

from models.client import ModelClient
from modes.debate import run_debate_streaming


def test_gradio_flow():
    print("Testing Gradio debate flow...")
    print()
    
    client = ModelClient()
    
    for i, result in enumerate(run_debate_streaming(
        topic="Cities are better than villages",
        for_persona="idealist strategist",
        against_persona="skeptical engineer",
        max_rounds=2,
        aggression=6,
        rigor=7,
        length=80,
        summary_enabled=True,
        client=client,
    )):
        print(f"Yield {i+1}:")
        print(f"  Transcript turns: {len(result.transcript)}")
        if result.transcript:
            last_turn = result.transcript[-1]
            print(f"  Last turn ({last_turn.speaker}):")
            print(f"    {last_turn.content[:100]}...")
        if result.judge_summary:
            print(f"  Judge: {result.judge_summary[:100]}...")
        print()


if __name__ == "__main__":
    test_gradio_flow()
