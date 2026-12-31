"""Automated tests verifying Strict Edexcel Examiner catches unit, sig-fig, g=10, red-flag, and 6-mark rubric rules."""

from __future__ import annotations

import json

import pytest

from agent.llm.providers import MockLLMProvider
from agent.modes.examiner_grader import ExaminerGraderAgent
from agent.tools.six_mark_rubric import calculate_six_mark_score
from agent.tools.units_sigfigs import audit_student_answer, count_significant_figures


def test_sig_fig_counter():
    assert count_significant_figures("5.5") == 2
    assert count_significant_figures("5.49") == 3
    assert count_significant_figures("0.00450") == 3
    assert count_significant_figures("1.60") == 3
    assert count_significant_figures("9") == 1


@pytest.mark.asyncio
async def test_examiner_catches_missing_unit_even_if_llm_overawards(db_conn):
    """If student omits SI unit on a Calculate answer, deterministic audit MUST withhold the final mark."""
    overly_generous_llm = MockLLMProvider(
        responses=[
            json.dumps(
                {
                    "marks_awarded": 3,
                    "marks_total": 3,
                    "breakdown": [
                        {"point_id": "MP1", "awarded": True, "criterion": "Use a = (v-u)/t", "justification": "Correct"},
                        {"point_id": "MP2", "awarded": True, "criterion": "Use F = ma", "justification": "Correct"},
                        {"point_id": "MP3", "awarded": True, "criterion": "F = 117 N", "justification": "Correct value"},
                    ],
                    "examiner_summary": "Good calculation.",
                    "exam_english_rewrite": "a = 1.5 m s^-2, F = ma = 78 x 1.5 = 117 N.",
                    "extra_pitfall_tags": [],
                }
            )
        ]
    )
    examiner = ExaminerGraderAgent(overly_generous_llm)
    verdict = await examiner.grade(
        conn=db_conn,
        question="A 78 kg cyclist accelerates uniformly from rest to 12.0 m s^-1 in 8.0 s. Calculate the resultant force.",
        student_answer="a = 12.0 / 8.0 = 1.5\nF = 78 * 1.5 = 117",
        marks_total=3,
        command_word="Calculate",
    )

    flag_codes = {f.code for f in verdict.deterministic_flags}
    assert "missing_unit" in flag_codes
    assert "missing_unit" in verdict.pitfall_tags
    assert verdict.marks_awarded <= 2  # Final mark withheld per 9PH0 MS Note 2.1


@pytest.mark.asyncio
async def test_examiner_catches_show_that_insufficient_sig_figs(db_conn):
    """Show that target 5.5 Ohm (2 s.f.) requires >= 3 s.f. (e.g. 5.49 Ohm); writing 5.5 loses final mark."""
    generous_llm = MockLLMProvider(
        responses=[
            json.dumps(
                {
                    "marks_awarded": 3,
                    "marks_total": 3,
                    "breakdown": [
                        {"point_id": "MP1", "awarded": True, "criterion": "Use R = rho l / A", "justification": "Seen"},
                        {"point_id": "MP2", "awarded": True, "criterion": "Substitution", "justification": "Seen"},
                        {"point_id": "MP3", "awarded": True, "criterion": "R = 5.49 Ohm", "justification": "Seen"},
                    ],
                    "examiner_summary": "Calculation shown.",
                    "exam_english_rewrite": "R = (4.90 x 10^-7 x 1.40) / (1.25 x 10^-7) = 5.49 Ohm (~ 5.5 Ohm).",
                    "extra_pitfall_tags": [],
                }
            )
        ]
    )
    examiner = ExaminerGraderAgent(generous_llm)
    verdict = await examiner.grade(
        conn=db_conn,
        question="A wire of length 1.40 m and area 1.25 x 10^-7 m^2 has resistivity 4.90 x 10^-7 Ohm m. Show that its resistance is about 5.5 Ohm.",
        student_answer="R = rho * l / A = (4.90 x 10^-7 * 1.40) / (1.25 x 10^-7) = 5.5 Ohm",
        marks_total=3,
        command_word="Show that",
    )

    flag_codes = {f.code for f in verdict.deterministic_flags}
    assert "show_that_insufficient_sf" in flag_codes
    assert "show_that_sf" in verdict.pitfall_tags
    assert verdict.marks_awarded <= 2

    # Showing 3 s.f. (5.49 Ohm) must NOT trigger the s.f. penalty
    ok_audit = audit_student_answer(
        question="Show that its resistance is about 5.5 Ohm.",
        student_answer="R = (4.90 x 10^-7 * 1.40) / (1.25 x 10^-7) = 5.49 Ohm",
        command_word="Show that",
    )
    assert "show_that_insufficient_sf" not in {f.code for f in ok_audit.flags}


def test_audit_catches_g_ten_premature_1sf_conclusion_and_red_flags():
    # g = 10 & premature 1 s.f.
    a1 = audit_student_answer(
        question="A 2.50 kg mass falls freely from rest. Calculate its weight.",
        student_answer="W = m g = 2.50 * 10 N kg^-1, g = 10, so W = 30 N",
        command_word="Calculate",
    )
    codes1 = {f.code for f in a1.flags}
    assert "g_ten_penalty" in codes1
    assert "too_few_sf" in codes1

    # Examiner Report phrasing traps
    a2 = audit_student_answer(
        question="Explain how a standing wave forms and how repeating readings helps.",
        student_answer="Waves superimpose to form nodes. Repeating readings reduces random errors and we can use better equipment.",
        command_word="Explain",
    )
    codes2 = {f.code for f in a2.flags}
    assert "superimpose" in codes2
    assert "reduce_random_errors_directly" in codes2
    assert "vague_better_equipment" in codes2

    # Missing conclusion on Deduce
    a3 = audit_student_answer(
        question="Deduce whether the coin is made of pure gold (density 19300 kg m^-3).",
        student_answer="density = 11.2e-3 / 5.94e-7 = 1.89 x 10^4 kg m^-3",
        command_word="Deduce",
    )
    assert "missing_conclusion" in {f.code for f in a3.flags}


@pytest.mark.asyncio
async def test_six_mark_ic_linkage_matrix_enforced_strictly(db_conn):
    """Official Pearson 9PH0 table: 4 IC points -> max 3 IC + max 1 linkage = 4/6 (NOT 5/6!)."""
    assert calculate_six_mark_score(6, 2).total_mark == 6
    assert calculate_six_mark_score(5, 2).total_mark == 5
    res_4 = calculate_six_mark_score(4, 2)
    assert (res_4.ic_mark, res_4.linkage_mark_awarded, res_4.total_mark) == (3, 1, 4)
    res_2 = calculate_six_mark_score(2, 2)
    assert (res_2.ic_mark, res_2.linkage_mark_awarded, res_2.total_mark) == (2, 0, 2)

    # Verify ExaminerGraderAgent clamps an LLM proposing illegal 4 IC + 2 linkage -> 4/6
    bad_math_llm = MockLLMProvider(
        responses=[
            json.dumps(
                {
                    "marks_awarded": 5,
                    "marks_total": 6,
                    "breakdown": [
                        {"point_id": f"IC{i}", "awarded": i <= 4, "criterion": f"IC{i}", "justification": "ok"}
                        for i in range(1, 7)
                    ],
                    "six_mark_ic_points_hit": 4,
                    "six_mark_linkage_proposed": 2,
                    "examiner_summary": "Four IC points covered.",
                    "exam_english_rewrite": "Full 6-point linked answer.",
                    "extra_pitfall_tags": [],
                }
            )
        ]
    )
    examiner = ExaminerGraderAgent(bad_math_llm)
    verdict = await examiner.grade(
        conn=db_conn,
        question="*Explain what happens to the brightness of bulb 1 and bulb 2 when switch S2 is closed.",
        student_answer="Total resistance decreases so current in bulb 2 increases and bulb 2 gets brighter.",
        marks_total=6,
        command_word="Explain",
        is_six_marker=True,
    )
    assert verdict.six_mark_detail is not None
    assert verdict.six_mark_detail.ic_mark == 3
    assert verdict.six_mark_detail.linkage_mark_awarded == 1
    assert verdict.marks_awarded == 4
