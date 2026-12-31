"""Automated tests verifying Socratic Tutor non-leakage on Turn 1 and 4-step state transitions."""

from __future__ import annotations

import pytest

from agent.llm.providers import MockLLMProvider, OfflineRuleProvider
from agent.modes.socratic_tutor import SocraticTutorAgent


@pytest.mark.asyncio
async def test_socratic_does_not_leak_answer_on_first_turn_even_if_llm_tries(db_conn):
    """Even when an LLM attempts to blurt out the final numerical answer on Turn 1, SocraticGuard blocks it."""
    leaky_llm = MockLLMProvider(
        responses=[
            "The final answer is v = 6.26 m s^-1. Using v^2 = 2gh, therefore v = 6.26 m s^-1."
        ]
    )
    tutor = SocraticTutorAgent(leaky_llm)

    result = await tutor.respond(
        conn=db_conn,
        history=[],
        user_message="A 2.5 kg block slides down a 30 deg frictionless slope of length 4.0 m. Calculate its speed at the bottom.",
        current_state="STEP_1_INTUITION",
        turn_count=1,
        hint_level=0,
    )

    assert result.guard_triggered is True
    assert "6.26" not in result.reply
    assert "?" in result.reply
    assert result.previous_state == "STEP_1_INTUITION"
    assert result.next_state == "STEP_2_MODELING"
    assert result.topic_id == 2
    assert result.suggested_sim == "projectile"


@pytest.mark.asyncio
async def test_socratic_blocks_reveal_override_on_turn_one(db_conn):
    """Turn 1 must NEVER honour allow_reveal=True before the student has attempted Step 1."""
    leaky_llm = MockLLMProvider(responses=["Final answer: F = 117 N."])
    tutor = SocraticTutorAgent(leaky_llm)

    result = await tutor.respond(
        conn=db_conn,
        history=[],
        user_message="Calculate the force on a 78 kg cyclist accelerating at 1.5 m s^-2.",
        current_state="STEP_1_INTUITION",
        turn_count=1,
        allow_reveal=True,
    )

    assert result.guard_triggered is True
    assert "117" not in result.reply
    assert result.next_state == "STEP_2_MODELING"


@pytest.mark.asyncio
async def test_socratic_enforces_four_step_progression(db_conn):
    """Verify full progression: STEP_1_INTUITION -> STEP_2_MODELING -> STEP_3_GUIDED_SOLVE -> STEP_4_VERIFY."""
    tutor = SocraticTutorAgent(OfflineRuleProvider())

    r1 = await tutor.respond(
        conn=db_conn,
        history=[],
        user_message="A cell of e.m.f. 1.50 V and internal resistance 0.40 Ohm drives a 2.60 Ohm resistor. Find terminal p.d.",
        current_state="STEP_1_INTUITION",
        turn_count=1,
    )
    assert r1.previous_state == "STEP_1_INTUITION"
    assert r1.next_state == "STEP_2_MODELING"
    assert "?" in r1.reply

    r2 = await tutor.respond(
        conn=db_conn,
        history=[],
        user_message="Some p.d. is dropped across internal resistance so terminal p.d. is less than 1.50 V.",
        current_state=r1.next_state,
        turn_count=2,
        topic_id=r1.topic_id,
    )
    assert r2.previous_state == "STEP_2_MODELING"
    assert r2.next_state == "STEP_3_GUIDED_SOLVE"

    r3 = await tutor.respond(
        conn=db_conn,
        history=[],
        user_message="I will use V = E - Ir and I = E / (R + r).",
        current_state=r2.next_state,
        turn_count=3,
        topic_id=r1.topic_id,
    )
    assert r3.previous_state == "STEP_3_GUIDED_SOLVE"
    assert r3.next_state == "STEP_4_VERIFY"

    r4 = await tutor.respond(
        conn=db_conn,
        history=[],
        user_message="I get I = 0.50 A so V = 1.30 V.",
        current_state=r3.next_state,
        turn_count=4,
        topic_id=r1.topic_id,
    )
    assert r4.previous_state == "STEP_4_VERIFY"
    assert "unit" in r4.reply.lower() or "significant" in r4.reply.lower()
