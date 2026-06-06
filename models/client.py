from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from config import DEFAULT_MODEL_NAME, MODAL_API_KEY, MODAL_ENDPOINT_URL, USE_CACHE
from prompts import (
    build_alter_ego_prompt,
    build_bad_advisor_prompt,
    build_debate_against_prompt,
    build_debate_for_prompt,
    build_debate_summary_prompt,
    build_debate_turn_prompt,
    build_mirror_persona_prompt,
    build_mirror_response_prompt,
    build_mirror_summary_prompt,
    build_trait_extraction_prompt,
)
from utils.text import extract_json_object, invert_trait_label, safe_excerpt
from models.schemas import (
    AdvisorResult,
    DebateResult,
    MirrorChatMessage,
    MirrorResult,
    ResultMetadata,
    SideResult,
    Trait,
)


@dataclass
class ModelClient:
    endpoint_url: str = MODAL_ENDPOINT_URL
    api_key: str = MODAL_API_KEY
    model_name: str = DEFAULT_MODEL_NAME
    timeout: float = 180.0

    def _remote_generate(self, prompt: str, mode: str, params: dict[str, Any] | None = None) -> str:
        if not self.endpoint_url:
            raise RuntimeError("Remote endpoint is not configured.")
        payload = {
            "model": self.model_name,
            "mode": mode,
            "prompt": prompt,
            "params": params or {},
            "_auth": self.api_key,
        }
        timeout = httpx.Timeout(connect=self.timeout, read=self.timeout, write=10.0, pool=10.0)
        with httpx.Client(timeout=timeout) as client:
            response = client.post(self.endpoint_url, json=payload)
            response.raise_for_status()
            body = response.json()
        text = body.get("text") or body.get("content") or body.get("result")
        if not text:
            raise RuntimeError("Remote endpoint returned an empty completion.")
        return text

    def generate_text(self, prompt: str, mode: str, params: dict[str, Any] | None = None) -> str:
        if self.endpoint_url:
            try:
                return self._remote_generate(prompt, mode, params)
            except Exception as e:
                import sys
                print(f"[ModelClient] Remote generation failed for mode={mode}: {type(e).__name__}: {e}", file=sys.stderr)
                if not USE_CACHE:
                    raise
        return self._local_generate(prompt, mode, params or {})

    def _local_generate(self, prompt: str, mode: str, params: dict[str, Any]) -> str:
        if mode == "debate_turn":
            side = params.get("side", "for")
            topic = params.get("topic", "the topic")
            persona = params.get("persona", "A sharp thinker")
            round_index = int(params.get("round_index", 1))
            max_rounds = int(params.get("max_rounds", 1))
            opponent = params.get("opponent_text") or "the opening claim"
            own_previous = params.get("own_previous") or ""
            opener = "opens" if round_index == 1 else "pushes back"
            bridge = f" After hearing '{safe_excerpt(opponent, 80)}', it responds directly and keeps the exchange moving."
            memory = f" It also threads in its earlier point: {safe_excerpt(own_previous, 70)}" if own_previous else ""
            ending = " The position stays bold without losing the thread." if side == "for" else " The counterpoint lands with fresh skepticism."
            return (
                f"{persona} {opener} on {topic} in round {round_index} of {max_rounds}."
                f"{bridge}{memory}{ending}"
            )
        if mode == "debate_summary":
            transcript_text = safe_excerpt(params.get("transcript_text", ""), 240)
            return (
                f"Neutral summary: the debate kept tightening around {safe_excerpt(params.get('topic', 'the topic'), 80)}."
                f" The FOR side’s strongest move was staying constructive; the AGAINST side’s strongest move was pressure-testing the assumptions."
                f" Edge: {params.get('edge', 'FOR')}."
                f" Transcript signal: {transcript_text}"
            )
        if mode == "debate_for":
            return (
                f"{params.get('persona', 'A sharp thinker')} argues for {params.get('topic', 'the topic')} "
                f"with a confident grin. The case is simple: {safe_excerpt(params.get('topic', 'the topic'), 80)} "
                f"feels better when you lean into {params.get('persona', 'the premise')}. "
                f"Point one: it is practical. Point two: it creates momentum. Point three: it makes life more interesting."
            )
        if mode == "debate_against":
            return (
                f"{params.get('persona', 'A skeptical thinker')} pushes back on {params.get('topic', 'the topic')} "
                f"with polite menace. The argument is that the idea is charming, but not sturdy enough to survive contact "
                f"with reality. It sounds exciting, yes, but the costs, contradictions, and hidden friction deserve a hard look."
            )
        if mode == "judge":
            return "Verdict: the FOR side is more alive, but the AGAINST side is more disciplined. Winner: the FOR side by charm."
        if mode == "alter_ego":
            return (
                f"Alter ego: {safe_excerpt(params.get('profile', 'a strange profile'), 120)}. "
                "They enter rooms like a rumor and leave like a warning label."
            )
        if mode == "bad_advisor":
            return (
                f"{params.get('advisor_type', 'The Bad Advisor')} says: {safe_excerpt(params.get('text', ''), 110)} "
                "Ignore your instincts, choose the most theatrical option, and call it a personality."
            )
        if mode == "traits":
            return (
                '{"traits":['
                '{"name":"curious","evidence":"you ask a lot of questions","confidence":"high"},'
                '{"name":"self-aware","evidence":"you reflect on your own behavior","confidence":"medium"},'
                '{"name":"restless","evidence":"you keep searching for the next thing","confidence":"medium"}'
                ']}'
            )
        if mode == "mirror_persona":
            text = params.get("text", "")
            return (
                f"A reflective counterpart built from: {safe_excerpt(text, 80)}. "
                "They notice patterns you miss, name tensions you avoid, and speak in the second person like an honest friend."
            )
        if mode == "mirror_response":
            is_bad = params.get("is_bad_advisor", False)
            is_initial = params.get("is_initial", False)
            if is_initial:
                if is_bad:
                    return "Hi. I'm your mirror, but I only give terrible advice. What's the worst thing on your mind today?"
                return "Hello. I'm the version of you that says the quiet parts out loud. What's on your mind?"
            user_msg = params.get("user_message", "")
            if is_bad:
                return f"{safe_excerpt(user_msg, 60)}? Easy. Do the opposite of what feels right. Trust me, I'm always wrong."
            return f"{safe_excerpt(user_msg, 60)}... I hear that. Let's look at it from the other side. What if the assumption underneath it isn't true?"
        if mode == "mirror_summary":
            return (
                "Session Summary:\n"
                "- The mirror surfaced hidden tensions in your self-description.\n"
                "- Key theme: what you call a strength often contains its own shadow.\n"
                "- Recommended next step: write down one assumption you made today and flip it."
            )
        return prompt

    def generate_for_debate(self, topic: str, persona: str, aggression: int, rigor: int, length: int) -> str:
        prompt = build_debate_for_prompt(topic, persona, aggression, rigor, length)
        return self.generate_text(prompt, "debate_for", {"topic": topic, "persona": persona})

    def generate_against_debate(self, topic: str, persona: str, aggression: int, rigor: int, length: int) -> str:
        prompt = build_debate_against_prompt(topic, persona, aggression, rigor, length)
        return self.generate_text(prompt, "debate_against", {"topic": topic, "persona": persona})

    def extract_traits(self, text: str) -> list[Trait]:
        prompt = build_trait_extraction_prompt(text)
        raw = self.generate_text(prompt, "traits", {"text": text})
        parsed = self._parse_trait_payload(raw)
        if parsed:
            return parsed
        return self._fallback_traits(text)

    @staticmethod
    def _parse_trait_payload(raw: str) -> list[Trait]:
        payload = extract_json_object(raw)
        if not payload:
            return []
        raw_traits = payload.get("traits")
        if not isinstance(raw_traits, list):
            return []
        parsed: list[Trait] = []
        for entry in raw_traits[:5]:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name")
            if not isinstance(name, str):
                continue
            clean_name = name.strip().lower()
            if not clean_name:
                continue
            evidence_raw = entry.get("evidence", "")
            evidence = evidence_raw.strip() if isinstance(evidence_raw, str) else ""
            parsed.append(
                Trait(
                    name=clean_name,
                    evidence=evidence,
                    inversion=invert_trait_label(clean_name),
                )
            )
        return parsed

    @staticmethod
    def _fallback_traits(text: str) -> list[Trait]:
        words = [word.strip(".,!?") for word in text.split() if len(word.strip(".,!?")) > 4]
        seed_traits = words[:4] or ["curious", "restless", "precise"]
        traits: list[Trait] = []
        for word in seed_traits:
            traits.append(
                Trait(
                    name=word.lower(),
                    evidence=f"it appears in the source text around '{word.lower()}'.",
                    inversion=invert_trait_label(word),
                )
            )
        return traits

    def generate_alter_ego(self, traits: list[Trait]) -> str:
        inverted_profile = ", ".join(f"{trait.name} → {trait.inversion}" for trait in traits)
        prompt = build_alter_ego_prompt(inverted_profile)
        return self.generate_text(prompt, "alter_ego", {"profile": inverted_profile})

    def generate_bad_advisor(self, text: str, advisor_type: str) -> AdvisorResult:
        prompt = build_bad_advisor_prompt(advisor_type, text)
        advice = self.generate_text(prompt, "bad_advisor", {"text": text, "advisor_type": advisor_type})
        return AdvisorResult(name=advisor_type, advice=advice)

    def create_mirror_persona(self, text: str) -> str:
        prompt = build_mirror_persona_prompt(text)
        return self.generate_text(prompt, "mirror_persona", {"text": text})

    def generate_mirror_response(
        self,
        history: list[MirrorChatMessage],
        user_message: str,
        persona: str,
        is_bad_advisor: bool,
        is_initial: bool = False,
    ) -> str:
        history_text = "\n".join(
            f"{'User' if msg.role == 'user' else 'Mirror'}: {msg.content}"
            for msg in history
        )
        prompt = build_mirror_response_prompt(
            history_text=history_text,
            user_message=user_message,
            persona=persona,
            is_bad_advisor=is_bad_advisor,
            is_initial=is_initial,
        )
        return self.generate_text(
            prompt,
            "mirror_response",
            {
                "persona": persona,
                "is_bad_advisor": is_bad_advisor,
                "is_initial": is_initial,
                "user_message": user_message,
            },
        )

    def generate_mirror_summary(self, history: list[MirrorChatMessage], is_bad_advisor: bool) -> str:
        history_text = "\n".join(
            f"{'User' if msg.role == 'user' else 'Mirror'}: {msg.content}"
            for msg in history
        )
        prompt = build_mirror_summary_prompt(history_text, is_bad_advisor)
        return self.generate_text(
            prompt,
            "mirror_summary",
            {"is_bad_advisor": is_bad_advisor},
        )
