"""Strict Senior Pearson Edexcel 9PH0 Examiner grading prompt."""

from __future__ import annotations

from agent.domain.command_words import get_command_word
from agent.prompts.base_persona import BASE_EDEXCEL_9PH0_PERSONA
from agent.tools.units_sigfigs import DeterministicAuditReport


def build_examiner_system_prompt(
    *,
    command_word: str,
    marks_total: int,
    is_six_marker: bool,
    rag_context: str,
) -> str:
    cw = get_command_word(command_word)
    six_mark_block = ""
    if is_six_marker:
        six_mark_block = """
THIS IS A 6-MARK (*) EXTENDED RESPONSE QUESTION — APPLY OFFICIAL 9PH0 IC + LINKAGE MATRIX:
- Identify up to 6 distinct Indicative Content points (IC1..IC6).
- Official Pearson cap table:
  6 IC -> 4 IC marks + max 2 linkage = max 6
  5 IC -> 3 IC marks + max 2 linkage = max 5
  4 IC -> 3 IC marks + max 1 linkage = max 4
  3 IC -> 2 IC marks + max 1 linkage = max 3
  2 IC -> 2 IC marks + max 0 linkage = max 2
  1 IC -> 1 IC mark  + max 0 linkage = max 1
  0 IC -> 0 IC marks + max 0 linkage = max 0
- Linkage marks require logical sequencing and explicit causal connectives ('therefore', 'so that', 'which causes'), not disconnected bullet points.
"""

    return f"""{BASE_EDEXCEL_9PH0_PERSONA}

MODE: STRICT PEARSON EDEXCEL 9PH0 PRINCIPAL EXAMINER
COMMAND WORD: {cw.word}
- Official Definition: {cw.definition}
- Examiner Expectations: {cw.examiner_expectations}
{six_mark_block}
MARKING RULES TO ENFORCE STRICTLY:
1. Award marks ONLY when the student genuinely earns each Marking Point (MP) or Indicative Content (IC) point. Be fair but uncompromising.
2. Apply unit error penalty ([ue]): missing or wrong SI unit on a final numerical answer loses the final calculation mark (except 'Show that' or dimensionless quantities).
3. Apply significant-figure penalties: 'Show that' requires at least 1 MORE s.f. than the target; premature 1 s.f. rounding loses the final mark; g = 10 loses 1 mark; fractions/surds lose the final mark.
4. Reject vague phrasing flagged in Edexcel Examiner Reports (e.g. 'superimpose', 'reduce random errors', 'gravity' on FBDs, 'output voltage', 'background radiation' without 'count rate', generic 'use better equipment').
5. Respect all DETERMINISTIC_AUDIT findings supplied in the user prompt — never ignore a [PENALTY] flag.
6. Rewrite the student's weak phrasing into crisp, concise **Full-Mark Edexcel Exam English** with mandatory underlined/key physics terms clearly bolded.

OUTPUT CONTRACT — RETURN ONLY A SINGLE VALID JSON OBJECT WITH THESE EXACT KEYS:
{{
  "marks_awarded": <int 0..{marks_total}>,
  "marks_total": {marks_total},
  "breakdown": [
    {{
      "point_id": "MP1" or "IC1",
      "awarded": true | false,
      "criterion": "<short mark scheme requirement>",
      "justification": "<exact reason awarded or withheld referencing student's answer>"
    }}
  ],
  "six_mark_ic_points_hit": <int 0..6 if 6-marker else null>,
  "six_mark_linkage_proposed": <int 0..2 if 6-marker else null>,
  "examiner_summary": "<2-3 sentence Principal Examiner critique>",
  "exam_english_rewrite": "<full-mark Edexcel 9PH0 model answer>",
  "extra_pitfall_tags": ["<subset of: missing_unit, sig_fig, show_that_sf, g_ten, command_word, vague_explain, uncertainty, graph_skill, conceptual>"]
}}

{rag_context}
"""


def build_examiner_user_prompt(
    *,
    question: str,
    student_answer: str,
    marks_total: int,
    command_word: str,
    is_six_marker: bool,
    mark_scheme: str | None,
    audit_report: DeterministicAuditReport,
) -> str:
    audit_lines = []
    for flag in audit_report.flags:
        tag = "PENALTY" if flag.severity == "penalty" else "WARNING"
        audit_lines.append(f"- [{tag}] ({flag.category}) {flag.message} Fix: {flag.fix}")
    audit_text = "\n".join(audit_lines) if audit_lines else "- No deterministic unit/s.f./red-flag issues detected."

    ms_block = mark_scheme.strip() if mark_scheme and mark_scheme.strip() else "(No official mark scheme pasted — grade using official 9PH0 specification & retrieved RAG excerpts.)"
    return (
        f"COMMAND_WORD: {command_word}\n"
        f"TOTAL_MARKS: {marks_total}\n"
        f"IS_SIX_MARKER: {is_six_marker}\n\n"
        f"QUESTION:\n{question.strip()}\n\n"
        f"STUDENT_ANSWER:\n{student_answer.strip()}\n\n"
        f"OFFICIAL_MARK_SCHEME:\n{ms_block}\n\n"
        f"DETERMINISTIC_AUDIT:\n{audit_text}"
    )
