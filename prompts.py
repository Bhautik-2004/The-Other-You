from __future__ import annotations

from textwrap import dedent


def build_debate_for_prompt(topic: str, persona: str, aggression: int, rigor: int, length: int = 80) -> str:
    return f"""{persona} argues FOR: {topic}

Use simple everyday words. Keep it short.

Example:
Cities have way better jobs. You can find any doctor or school you need. Everything's closer together so it's more convenient.

Your turn:"""


def build_debate_against_prompt(topic: str, persona: str, aggression: int, rigor: int, length: int = 80) -> str:
    return f"""{persona} argues AGAINST: {topic}

Use simple everyday words. Keep it short.

Example:
Cities are too crowded and expensive. The pollution and stress make people sick. Villages are cleaner and healthier.

Your turn:"""


def build_debate_turn_prompt(
    topic: str,
    side: str,
    persona: str,
    round_index: int,
    max_rounds: int,
    aggression: int,
    rigor: int,
    length: int = 80,
    previous_opponent_text: str | None = None,
    previous_own_text: str | None = None,
) -> str:
    if not previous_opponent_text:
        return build_debate_for_prompt(topic, persona, aggression, rigor, length) if side == "for" else build_debate_against_prompt(topic, persona, aggression, rigor, length)
    
    return f"""{persona} argues {side.upper()} about: {topic}

Use simple everyday words. Keep it short.

Opponent said: {previous_opponent_text}

Example:
That's not the real issue. Cities can grow and adapt. Villages just can't keep up with modern needs.

Your turn:"""


def build_debate_summary_prompt(topic: str, transcript_text: str, for_persona: str, against_persona: str) -> str:
    return f"""You are a neutral judge summarizing a debate about: {topic}

Transcript:
{transcript_text}

Example summary:
The FOR side argued cities offer superior opportunities while the AGAINST side emphasized environmental sustainability. Both had merit, but FOR provided more concrete examples. The debate highlighted tension between progress and sustainability.

Your summary:"""


def build_trait_extraction_prompt(text: str) -> str:
    return dedent(
        f"""
        Extract 3-5 latent personality traits from the following self-description.

        Return ONLY a JSON object, with no markdown fences and no extra commentary.
        Use this exact schema:
        {{
          "traits": [
            {{"name": "<one or two words>", "evidence": "<short quote or paraphrase from the text>", "confidence": "low" | "medium" | "high"}}
          ]
        }}

        Rules:
        - Provide 3 to 5 traits total.
        - Each "name" must be one or two lowercase words.
        - Each "evidence" must be a short quote or paraphrase actually present in the text.
        - Skip a trait if you cannot find supporting evidence in the text.
        - "confidence" reflects how strongly the text supports the trait.

        Text:
        {text}
        """
    ).strip()


def build_trait_inversion_prompt(traits_json: str) -> str:
    return dedent(
        f"""
        Invert these traits into an alter-ego profile.
        Keep the result playful but psychologically legible.
        Traits JSON:
        {traits_json}
        """
    ).strip()


def build_alter_ego_prompt(inverted_traits: str) -> str:
    return f"""Create an alter ego from these traits: {inverted_traits}

Example:
The Quiet Storm moves through life with deliberate slowness, questioning every assumption. Where most rush to conclusions, they pause to examine the foundations.

Your alter ego:"""


def build_bad_advisor_prompt(advisor_type: str, text: str) -> str:
    return f"""You are {advisor_type}, a terrible advisor who gives absurd but funny advice.

Person says: {text}

Example:
Obviously quit your job and become a professional mime. Communication is overrated anyway.

Your bad advice:"""


def build_mirror_persona_prompt(text: str) -> str:
    return f"""Create a mirror persona from: {text}

Example:
You think deeply before acting, but sometimes that carefulness becomes hesitation. You value authenticity but occasionally hide behind analysis.

Your persona:"""


def build_mirror_response_prompt(
    history_text: str,
    user_message: str,
    persona: str,
    is_bad_advisor: bool,
    is_initial: bool,
) -> str:
    if is_initial:
        if is_bad_advisor:
            return f"""You are a mirror who gives terrible advice. Persona: {persona}

Example:
Hi! I'm your bad advisor. Tell me what's troubling you and I'll give you the worst solution possible.

Your greeting:"""
        else:
            return f"""You are a thoughtful mirror. Persona: {persona}

Example:
Hi, I'm your reflective mirror. I'll help you see yourself from different angles. What would you like to explore?

Your greeting:"""
    
    tone = "Give absurd advice that's funny but not harmful." if is_bad_advisor else "Offer thoughtful guidance that challenges assumptions."
    
    return f"""You are a mirror. {tone}

Persona: {persona}

History: {history_text}

User said: {user_message}

Example:
That's a common feeling. What if the thing you're avoiding is actually what you need most?

Your response:"""


def build_mirror_summary_prompt(history_text: str, is_bad_advisor: bool) -> str:
    mode_note = "This session included a bad advisor mode." if is_bad_advisor else "This session used standard advisor mode."
    return f"""Summarize this conversation:

{history_text}

{mode_note}

Example:
- Key theme: navigating tension between security and growth
- Pattern: tendency to overthink before committing
- Next step: make one small choice quickly this week

Your summary:"""
