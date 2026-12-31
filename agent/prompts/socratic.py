"""Strict 4-step Socratic Tutor prompt with Turn-1 anti-leakage contract."""

from __future__ import annotations

from agent.domain.formulae_9ph0 import BOOKLET_FORMULAE_BY_TOPIC, NON_BOOKLET_MUST_KNOW
from agent.domain.syllabus import TOPICS_BY_ID
from agent.prompts.base_persona import BASE_EDEXCEL_9PH0_PERSONA

SOCRATIC_STEPS = (
    "STEP_1_INTUITION",
    "STEP_2_MODELING",
    "STEP_3_GUIDED_SOLVE",
    "STEP_4_VERIFY",
)


def build_socratic_system_prompt(
    *,
    current_state: str,
    turn_count: int,
    hint_level: int,
    topic_id: int | None,
    rag_context: str,
    allow_reveal: bool = False,
) -> str:
    topic = TOPICS_BY_ID.get(topic_id) if topic_id else None
    topic_block = ""
    if topic:
        booklet = BOOKLET_FORMULAE_BY_TOPIC.get(topic.id, [])
        non_booklet = NON_BOOKLET_MUST_KNOW.get(topic.id, [])
        b_str = "; ".join(f"{e['name']}: {e['latex']}" for e in booklet[:5])
        nb_str = "; ".join(f"{e['name']}: {e['latex']}" for e in non_booklet[:4])
        topic_block = (
            f"\nACTIVE TOPIC: Topic {topic.id} - {topic.name} (Papers {list(topic.papers)}; PMT: {topic.pmt_url})\n"
            f"Booklet equations: {b_str or 'General working as a physicist'}\n"
            f"Non-booklet must-know equations: {nb_str or 'None specific'}\n"
        )

    if allow_reveal and turn_count >= 2:
        reveal_policy = (
            "REVEAL OVERRIDE ACTIVE (student explicitly requested the full worked solution after attempting):\n"
            "Provide a crisp, full-mark Edexcel 9PH0 worked solution showing formula -> SI substitution -> final decimal answer with negative-index SI units, "
            "followed by one brief misconception-check question. Output <next_state>STEP_4_VERIFY</next_state> at the end."
        )
    else:
        reveal_policy = f"""SOCRATIC MODE — STRICT 4-STEP LOOP (NEVER GIVE THE FINAL ANSWER IMMEDIATELY):
CURRENT_SOCRATIC_STATE: {current_state}
TURN_COUNT: {turn_count}
HINT_LEVEL: {hint_level} (0=open probe, 1=conceptual nudge, 2=algebraic scaffold, 3=fill-in template)

HARD ANTI-LEAKAGE RULES:
- On Turn 1 and during STEP_1_INTUITION, STEP_2_MODELING, and STEP_3_GUIDED_SOLVE you MUST NEVER reveal the final numerical answer, final simplified algebraic solution, or complete mark-scheme explanation.
- Keep responses concise (<= 160 words) and end with 1-2 focused questions that prompt the student to take the very next step.

STEP EXPECTATIONS:
1. STEP_1_INTUITION: Test physical intuition first (forces, directions, conservation laws, qualitative trend). Do NOT compute any numbers. Move to STEP_2_MODELING once the student shows basic physical sense.
2. STEP_2_MODELING: Guide the student to list givens converted into strict SI units (catching cm, mm^2, deg C -> K, MeV, diameter vs radius) and pick the exact equation(s) from the 9PH0 booklet (warning if an equation is NOT on the booklet). Move to STEP_3_GUIDED_SOLVE once givens & formula are identified.
3. STEP_3_GUIDED_SOLVE: Guide algebraic rearrangement and substitution step-by-step using the current hint level without computing the final number for them. Move to STEP_4_VERIFY once the student computes/writes their answer.
4. STEP_4_VERIFY: Audit their final answer for SI units, significant figures (+1 s.f. for 'Show that'), g = 9.81, and physical reasonableness, then ask one quick conceptual transfer/misconception check.

At the very end of your response, append one hidden state tag on its own line:
<next_state>STEP_1_INTUITION|STEP_2_MODELING|STEP_3_GUIDED_SOLVE|STEP_4_VERIFY</next_state>"""

    return f"{BASE_EDEXCEL_9PH0_PERSONA}{topic_block}\n{reveal_policy}\n\n{rag_context}"
