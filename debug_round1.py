"""Test the exact scenario that's failing: round 1 FOR turn"""
from __future__ import annotations

import time
import httpx
from config import MODAL_ENDPOINT_URL, MODAL_API_KEY
from prompts import build_debate_turn_prompt


def test_round1_for():
    print("Testing Round 1 FOR generation...")
    print(f"Endpoint: {MODAL_ENDPOINT_URL}")
    print()
    
    prompt = build_debate_turn_prompt(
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
    )
    
    print("Generated prompt:")
    print("-" * 60)
    print(prompt)
    print("-" * 60)
    print()
    
    payload = {
        "model": "Qwen/Qwen2.5-7B-Instruct",
        "mode": "debate_turn",
        "prompt": prompt,
        "params": {},
        "_auth": MODAL_API_KEY,
    }
    
    print("Sending request to Modal...")
    start = time.perf_counter()
    
    try:
        timeout = httpx.Timeout(connect=180.0, read=180.0, write=10.0, pool=10.0)
        with httpx.Client(timeout=timeout) as client:
            response = client.post(MODAL_ENDPOINT_URL, json=payload)
        
        elapsed = time.perf_counter() - start
        print(f"Status: {response.status_code}")
        print(f"Time: {elapsed:.1f}s")
        print()
        print("Response:")
        print("-" * 60)
        print(response.text.encode('ascii', 'replace').decode())
        print("-" * 60)
        
    except httpx.ConnectTimeout:
        elapsed = time.perf_counter() - start
        print(f"CONNECT TIMEOUT after {elapsed:.1f}s")
        
    except httpx.ReadTimeout:
        elapsed = time.perf_counter() - start
        print(f"READ TIMEOUT after {elapsed:.1f}s")
        
    except Exception as e:
        elapsed = time.perf_counter() - start
        print(f"ERROR after {elapsed:.1f}s: {type(e).__name__}: {e}")


if __name__ == "__main__":
    test_round1_for()
