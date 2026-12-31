"""Socratic Tutor Engine enforcing the 4-step pedagogical loop and Turn-1 anti-leakage guardrail."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field

from agent.domain.syllabus import TOPICS_BY_ID, infer_topic_from_text
from agent.llm.base import ChatMessage, LLMProvider
from agent.prompts.socratic import SOCRATIC_STEPS, build_socratic_system_prompt
from agent.rag.retriever import RetrievedChunk, format_rag_context, retrieve_context

_STATE_TAG_RE = re.compile(r"<next_state>\s*(STEP_[1-4]_[A-Z]+)\s*</next_state>", re.IGNORECASE)

# Answer-leak signatures forbidden on Turn 1 / pre-verification turns
_LEAK_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bfinal\s+answer\s*(?:is|:|=)", re.IGNORECASE),
    re.compile(r"\b(?:the\s+)?(?:answer|result|solution)\s*(?:is|:|=)\s*(?:[A-Za-z_]{1,4}\s*=\s*)?[-+]?\d", re.IGNORECASE),
    re.compile(
        r"\b(?:therefore|thus|hence|so|gives?|equals?|yields?)\b[^.?\n]{0,45}=\s*[-+]?(?!9\.81\b)\d+(?:\.\d+)?(?:\s*[x×\*]\s*10\^?[+-]?\d+)?\s*(?:m|s|N|J|W|V|A|C|F|T|Hz|Pa|K|Ω|kg|eV|MeV|rad)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:^|\n)\s*(?!g\s*=\s*9\.81)[A-Za-z_]{1,4}\s*=\s*[-+]?\d+(?:\.\d+)?(?:\s*[x×\*]\s*10\^?[+-]?\d+)?\s*(?:m\s*s\^?-?\d|m/s|N|J|W|V|A|Ω|kg|Pa|Hz|T|C|F)\b",
        re.IGNORECASE,
    ),
)


@dataclass
class SocraticTurnResult:
    reply: str
    previous_state: str
    next_state: str
    hint_level: int
    topic_id: int | None
    subtopic_id: str | None
    citations: list[RetrievedChunk] = field(default_factory=list)
    suggested_sim: str | None = None
    guard_triggered: bool = False
    provider: str = ""
    model: str = ""


def detect_answer_leak(text: str) -> bool:
    """Return True if a draft response appears to leak a solved final numerical answer."""
    return any(pattern.search(text) for pattern in _LEAK_PATTERNS)


def build_safe_socratic_fallback(
    *,
    current_state: str,
    topic_id: int | None,
) -> str:
    """Deterministic Socratic scaffold used if an LLM attempts to leak the answer early."""
    topic = TOPICS_BY_ID.get(topic_id) if topic_id else None
    topic_label = f"Topic {topic.id}: {topic.name}" if topic else "Edexcel 9PH0 Physics"

    if current_state == "STEP_1_INTUITION":
        return (
            f"Let's work through this **{topic_label}** problem step by step — I won't spoil the final answer on Turn 1!\n\n"
            "**Step 1 — Physical Intuition Check:**\n"
            "1. Which physical law, force balance, or conservation principle governs this situation?\n"
            "2. Qualitatively, what direction do the key quantities act and what should happen physically?\n\n"
            "Tell me your physical intuition first, and then we'll map the givens to your 9PH0 Data & Formulae booklet."
        )
    if current_state == "STEP_2_MODELING":
        return (
            "**Step 2 — Givens, SI Units & Formula Selection:**\n"
            "1. Which numerical quantities are given in the question, and do any need converting to base SI units (e.g. `mm -> m`, `°C -> K`, `MeV -> J`, diameter -> radius)?\n"
            "2. Which equation from the official **9PH0 Data & Formulae Booklet** connects those givens to your target unknown?"
        )
    return (
        "**Step 3 — Guided Algebraic & Numerical Step:**\n"
        "Try rearranging your chosen equation symbolically so the unknown is the subject, then substitute your SI-converted values (remembering $g = 9.81\\text{ m s}^{-2}$). "
        "What value and SI unit do you get?"
    )


class SocraticTutorAgent:
    """Executes one turn of the 4-step Edexcel 9PH0 Socratic tutoring loop."""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm

    async def respond(
        self,
        *,
        conn: sqlite3.Connection,
        history: list[ChatMessage],
        user_message: str,
        current_state: str = "STEP_1_INTUITION",
        turn_count: int = 1,
        hint_level: int = 0,
        topic_id: int | None = None,
        allow_reveal: bool = False,
    ) -> SocraticTurnResult:
        inferred_topic, inferred_sub = infer_topic_from_text(
            " ".join([m.content for m in history[-2:]] + [user_message])
        )
        effective_topic = topic_id or inferred_topic
        if current_state not in SOCRATIC_STEPS:
            current_state = "STEP_1_INTUITION"

        # Turn 1 must ALWAYS start at STEP_1_INTUITION and can NEVER reveal the final answer
        effective_reveal = bool(allow_reveal and turn_count >= 2)
        if turn_count <= 1:
            current_state = "STEP_1_INTUITION"

        chunks = retrieve_context(
            conn,
            user_message,
            top_k=5,
            corpus="all",
            topic_id=effective_topic,
            mode="socratic",
        )
        rag_context = format_rag_context(chunks)

        system_prompt = build_socratic_system_prompt(
            current_state=current_state,
            turn_count=turn_count,
            hint_level=hint_level,
            topic_id=effective_topic,
            rag_context=rag_context,
            allow_reveal=effective_reveal,
        )

        messages = [*history, ChatMessage(role="user", content=user_message)]
        llm_resp = await self.llm.generate(messages, system_prompt=system_prompt, temperature=0.25)
        raw_reply = llm_resp.content

        # Extract optional state transition tag
        next_state = self._parse_next_state(raw_reply, current_state, effective_reveal)
        clean_reply = _STATE_TAG_RE.sub("", raw_reply).strip()

        # Code-level Anti-Leakage Guardrail (strictly enforced on Turn 1 & pre-Step-4 turns)
        guard_triggered = False
        must_guard = (not effective_reveal) and (
            turn_count <= 1 or current_state in ("STEP_1_INTUITION", "STEP_2_MODELING")
        )
        if must_guard and (detect_answer_leak(clean_reply) or not clean_reply):
            guard_triggered = True
            clean_reply = build_safe_socratic_fallback(
                current_state=current_state,
                topic_id=effective_topic,
            )
            # Advance gently so student isn't stuck, while keeping answer hidden
            if current_state == "STEP_1_INTUITION":
                next_state = "STEP_2_MODELING"
            elif current_state == "STEP_2_MODELING":
                next_state = "STEP_3_GUIDED_SOLVE"

        # Guarantee Socratic response prompts the student to engage when not revealing
        if not effective_reveal and "?" not in clean_reply:
            clean_reply += "\n\nWhat do you think should be our very next step?"

        new_hint_level = min(3, hint_level + 1) if next_state == current_state else 0
        topic_spec = TOPICS_BY_ID.get(effective_topic) if effective_topic else None
        suggested_sim = topic_spec.suggested_sim if topic_spec else None

        return SocraticTurnResult(
            reply=clean_reply,
            previous_state=current_state,
            next_state=next_state,
            hint_level=new_hint_level,
            topic_id=effective_topic,
            subtopic_id=inferred_sub,
            citations=chunks,
            suggested_sim=suggested_sim,
            guard_triggered=guard_triggered,
            provider=llm_resp.provider,
            model=llm_resp.model,
        )

    @staticmethod
    def _parse_next_state(raw_reply: str, current_state: str, allow_reveal: bool) -> str:
        if allow_reveal:
            return "STEP_4_VERIFY"
        match = _STATE_TAG_RE.search(raw_reply)
        if match:
            candidate = match.group(1).upper()
            if candidate in SOCRATIC_STEPS:
                # Never jump straight from Step 1 to Step 4 in a single turn
                if current_state == "STEP_1_INTUITION" and candidate in ("STEP_3_GUIDED_SOLVE", "STEP_4_VERIFY"):
                    return "STEP_2_MODELING"
                return candidate
        # Default gentle forward transition
        idx = SOCRATIC_STEPS.index(current_state)
        return SOCRATIC_STEPS[min(len(SOCRATIC_STEPS) - 1, idx + 1)]
