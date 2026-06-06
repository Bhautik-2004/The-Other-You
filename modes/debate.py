from __future__ import annotations

from time import perf_counter
from typing import Generator

from analytics.logs import append_session_log, build_log_record
from models.client import ModelClient
from models.schemas import DebateResult, DebateTurn, ResultMetadata, SideResult
from prompts import build_debate_summary_prompt, build_debate_turn_prompt


def _transcript_text(transcript: list[DebateTurn]) -> str:
    return "\n\n".join(
        f"Round {turn.round_index} · {turn.speaker} ({turn.persona})\n{turn.content}"
        for turn in transcript
    )


def _generate_turn(
    client: ModelClient,
    *,
    topic: str,
    side: str,
    persona: str,
    round_index: int,
    max_rounds: int,
    aggression: int,
    rigor: int,
    length: int = 80,
    previous_opponent_text: str | None,
    previous_own_text: str | None,
) -> str:
    prompt = build_debate_turn_prompt(
        topic=topic,
        side=side,
        persona=persona,
        round_index=round_index,
        max_rounds=max_rounds,
        aggression=aggression,
        rigor=rigor,
        length=length,
        previous_opponent_text=previous_opponent_text,
        previous_own_text=previous_own_text,
    )
    return client.generate_text(
        prompt,
        "debate_turn",
        {
            "topic": topic,
            "side": side,
            "persona": persona,
            "round_index": round_index,
            "max_rounds": max_rounds,
            "aggression": aggression,
            "rigor": rigor,
            "length": length,
            "opponent_text": previous_opponent_text,
            "own_previous": previous_own_text,
        },
    )


def _generate_summary(
    client: ModelClient,
    *,
    topic: str,
    for_persona: str,
    against_persona: str,
    transcript: list[DebateTurn],
) -> str:
    transcript_text = _transcript_text(transcript)
    prompt = build_debate_summary_prompt(topic, transcript_text, for_persona, against_persona)
    return client.generate_text(
        prompt,
        "debate_summary",
        {
            "topic": topic,
            "for_persona": for_persona,
            "against_persona": against_persona,
            "transcript_text": transcript_text,
        },
    )


def run_debate(
    topic: str,
    for_persona: str,
    against_persona: str,
    aggression: int,
    rigor: int,
    length: int = 80,
    max_rounds: int = 3,
    summary_enabled: bool = True,
    client: ModelClient | None = None,
) -> DebateResult:
    active_client = client or ModelClient()
    started = perf_counter()

    transcript: list[DebateTurn] = []
    previous_for_text: str | None = None
    previous_against_text: str | None = None

    for round_index in range(1, max_rounds + 1):
        for_text = _generate_turn(
            active_client,
            topic=topic,
            side="for",
            persona=for_persona,
            round_index=round_index,
            max_rounds=max_rounds,
            aggression=aggression,
            rigor=rigor,
            length=length,
            previous_opponent_text=previous_against_text,
            previous_own_text=previous_for_text,
        )
        transcript.append(
            DebateTurn(
                round_index=round_index,
                speaker="For",
                persona=for_persona,
                content=for_text,
                responded_to=previous_against_text,
            )
        )

        against_text = _generate_turn(
            active_client,
            topic=topic,
            side="against",
            persona=against_persona,
            round_index=round_index,
            max_rounds=max_rounds,
            aggression=aggression,
            rigor=rigor,
            length=length,
            previous_opponent_text=for_text,
            previous_own_text=previous_against_text,
        )
        transcript.append(
            DebateTurn(
                round_index=round_index,
                speaker="Against",
                persona=against_persona,
                content=against_text,
                responded_to=for_text,
            )
        )

        previous_for_text = for_text
        previous_against_text = against_text

    judge_summary = _generate_summary(
        active_client,
        topic=topic,
        for_persona=for_persona,
        against_persona=against_persona,
        transcript=transcript,
    ) if summary_enabled else "Neutral summary skipped."

    latency_ms = int((perf_counter() - started) * 1000)
    result = DebateResult(
        topic=topic,
        for_side=SideResult(persona=for_persona, stance="for", content=previous_for_text or ""),
        against_side=SideResult(persona=against_persona, stance="against", content=previous_against_text or ""),
        judge_summary=judge_summary,
        transcript=transcript,
        max_rounds=max_rounds,
        metadata=ResultMetadata(
            latency_ms=latency_ms,
            prompt_lengths={
                "topic": len(topic),
                "for_persona": len(for_persona),
                "against_persona": len(against_persona),
                "rounds": max_rounds,
            },
            output_lengths={
                "for": len(previous_for_text or ""),
                "against": len(previous_against_text or ""),
                "summary": len(judge_summary),
                "transcript": sum(len(turn.content) for turn in transcript),
            },
            mode="debate",
        ),
    )
    append_session_log(
        build_log_record(
            "debate",
            topic=topic,
            for_persona=for_persona,
            against_persona=against_persona,
            aggression=aggression,
            rigor=rigor,
            length=length,
            max_rounds=max_rounds,
            summary_enabled=summary_enabled,
            latency_ms=latency_ms,
            output_length=sum(len(turn.content) for turn in transcript) + len(judge_summary),
        )
    )
    return result


def run_debate_streaming(
    topic: str,
    for_persona: str,
    against_persona: str,
    aggression: int,
    rigor: int,
    length: int = 80,
    max_rounds: int = 3,
    summary_enabled: bool = True,
    client: ModelClient | None = None,
) -> Generator[DebateResult, None, None]:
    active_client = client or ModelClient()
    started = perf_counter()

    transcript: list[DebateTurn] = []
    previous_for_text: str | None = None
    previous_against_text: str | None = None

    for round_index in range(1, max_rounds + 1):
        for_text = _generate_turn(
            active_client,
            topic=topic,
            side="for",
            persona=for_persona,
            round_index=round_index,
            max_rounds=max_rounds,
            aggression=aggression,
            rigor=rigor,
            length=length,
            previous_opponent_text=previous_against_text,
            previous_own_text=previous_for_text,
        )
        transcript.append(
            DebateTurn(
                round_index=round_index,
                speaker="For",
                persona=for_persona,
                content=for_text,
                responded_to=previous_against_text,
            )
        )
        previous_for_text = for_text

        yield DebateResult(
            topic=topic,
            for_side=SideResult(persona=for_persona, stance="for", content=previous_for_text or ""),
            against_side=SideResult(persona=against_persona, stance="against", content=previous_against_text or ""),
            judge_summary="",
            transcript=transcript,
            max_rounds=max_rounds,
            metadata=ResultMetadata(
                latency_ms=int((perf_counter() - started) * 1000),
                prompt_lengths={"topic": len(topic), "rounds": max_rounds},
                output_lengths={"transcript": sum(len(t.content) for t in transcript)},
                mode="debate",
            ),
        )

        against_text = _generate_turn(
            active_client,
            topic=topic,
            side="against",
            persona=against_persona,
            round_index=round_index,
            max_rounds=max_rounds,
            aggression=aggression,
            rigor=rigor,
            length=length,
            previous_opponent_text=for_text,
            previous_own_text=previous_against_text,
        )
        transcript.append(
            DebateTurn(
                round_index=round_index,
                speaker="Against",
                persona=against_persona,
                content=against_text,
                responded_to=for_text,
            )
        )
        previous_against_text = against_text

        yield DebateResult(
            topic=topic,
            for_side=SideResult(persona=for_persona, stance="for", content=previous_for_text or ""),
            against_side=SideResult(persona=against_persona, stance="against", content=previous_against_text or ""),
            judge_summary="",
            transcript=transcript,
            max_rounds=max_rounds,
            metadata=ResultMetadata(
                latency_ms=int((perf_counter() - started) * 1000),
                prompt_lengths={"topic": len(topic), "rounds": max_rounds},
                output_lengths={"transcript": sum(len(t.content) for t in transcript)},
                mode="debate",
            ),
        )

    judge_summary = _generate_summary(
        active_client,
        topic=topic,
        for_persona=for_persona,
        against_persona=against_persona,
        transcript=transcript,
    ) if summary_enabled else "Neutral summary skipped."

    latency_ms = int((perf_counter() - started) * 1000)
    result = DebateResult(
        topic=topic,
        for_side=SideResult(persona=for_persona, stance="for", content=previous_for_text or ""),
        against_side=SideResult(persona=against_persona, stance="against", content=previous_against_text or ""),
        judge_summary=judge_summary,
        transcript=transcript,
        max_rounds=max_rounds,
        metadata=ResultMetadata(
            latency_ms=latency_ms,
            prompt_lengths={
                "topic": len(topic),
                "for_persona": len(for_persona),
                "against_persona": len(against_persona),
                "rounds": max_rounds,
            },
            output_lengths={
                "for": len(previous_for_text or ""),
                "against": len(previous_against_text or ""),
                "summary": len(judge_summary),
                "transcript": sum(len(turn.content) for turn in transcript),
            },
            mode="debate",
        ),
    )
    append_session_log(
        build_log_record(
            "debate",
            topic=topic,
            for_persona=for_persona,
            against_persona=against_persona,
            aggression=aggression,
            rigor=rigor,
            length=length,
            max_rounds=max_rounds,
            summary_enabled=summary_enabled,
            latency_ms=latency_ms,
            output_length=sum(len(turn.content) for turn in transcript) + len(judge_summary),
        )
    )
    yield result

