from __future__ import annotations

from time import perf_counter

from analytics.logs import append_session_log, build_log_record
from models.client import ModelClient
from models.schemas import MirrorChatMessage, MirrorSession, MirrorResult, ResultMetadata, Trait
from utils.text import invert_trait_label
from utils.validation import ensure_nonempty, ensure_three_sentences


def _derive_traits(sentences: list[str]) -> list[Trait]:
    seed_traits = [
        ("curious", sentences[0]),
        ("self-aware", sentences[1]),
        ("restless", sentences[2]),
    ]
    traits: list[Trait] = []
    for name, evidence in seed_traits:
        traits.append(Trait(name=name, evidence=evidence, inversion=invert_trait_label(name)))
    return traits


def start_mirror_session(
    text: str,
    is_bad_advisor: bool = False,
    inversion_depth: int = 2,
    reveal_traits: bool = True,
    client: ModelClient | None = None,
) -> MirrorSession:
    """Create a mirror persona from the user's text and return an active session
    with an initial greeting."""
    active_client = client or ModelClient()
    cleaned_text = ensure_nonempty(text, "Mirror input")
    sentences = ensure_three_sentences(cleaned_text)
    started = perf_counter()

    traits = active_client.extract_traits(cleaned_text) or _derive_traits(sentences)
    if inversion_depth > 1:
        for trait in traits:
            trait.inversion = f"{trait.inversion} x{inversion_depth}"

    persona = active_client.create_mirror_persona(cleaned_text)

    greeting = active_client.generate_mirror_response(
        history=[],
        user_message="",
        persona=persona,
        is_bad_advisor=is_bad_advisor,
        is_initial=True,
    )

    latency_ms = int((perf_counter() - started) * 1000)
    session = MirrorSession(
        persona=persona,
        history=[MirrorChatMessage(role="assistant", content=greeting, is_bad_advisor=is_bad_advisor)],
        is_bad_advisor=is_bad_advisor,
        is_ended=False,
        summary="",
        traits=traits if reveal_traits else [],
    )

    append_session_log(
        build_log_record(
            "mirror",
            input_length=len(cleaned_text),
            latency_ms=latency_ms,
            output_length=len(greeting),
            is_bad_advisor=is_bad_advisor,
            inversion_depth=inversion_depth,
            reveal_traits=reveal_traits,
        )
    )
    return session


def send_mirror_message(
    user_message: str,
    session: MirrorSession,
    client: ModelClient | None = None,
) -> MirrorSession:
    """Append the user's message to the session and generate a mirror response."""
    if session.is_ended:
        return session

    active_client = client or ModelClient()
    cleaned_msg = ensure_nonempty(user_message, "Message")

    # Record user turn
    session.history.append(
        MirrorChatMessage(role="user", content=cleaned_msg, is_bad_advisor=session.is_bad_advisor)
    )

    response = active_client.generate_mirror_response(
        history=session.history[:-1],  # exclude the user message we just added
        user_message=cleaned_msg,
        persona=session.persona,
        is_bad_advisor=session.is_bad_advisor,
    )

    session.history.append(
        MirrorChatMessage(role="assistant", content=response, is_bad_advisor=session.is_bad_advisor)
    )
    return session


def toggle_mirror_advisor(session: MirrorSession, is_bad_advisor: bool) -> MirrorSession:
    """Update the advisor mode flag; subsequent responses will use the new mode."""
    session.is_bad_advisor = is_bad_advisor
    return session


def end_mirror_session(
    session: MirrorSession,
    client: ModelClient | None = None,
) -> MirrorSession:
    """Mark the session as ended and generate a final summary."""
    if session.is_ended:
        return session

    active_client = client or ModelClient()
    session.is_ended = True
    session.summary = active_client.generate_mirror_summary(
        history=session.history,
        is_bad_advisor=session.is_bad_advisor,
    )
    return session


def mirror_session_to_result(session: MirrorSession, original_text: str = "") -> MirrorResult:
    """Convert a session into the legacy MirrorResult shape for logging / display."""
    return MirrorResult(
        original_text=original_text,
        traits=session.traits,
        inverted_profile="; ".join(f"{t.name} becomes {t.inversion}" for t in session.traits),
        alter_ego=session.persona,
        history=session.history,
        summary=session.summary,
        is_ended=session.is_ended,
        metadata=ResultMetadata(mode="mirror"),
    )
