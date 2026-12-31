"""Strict Edexcel 9PH0 Examiner grading engine combining deterministic audits and LLM evaluation."""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from agent.domain.core_practicals import infer_core_practical_from_text
from agent.domain.syllabus import (
    PMT_PORTAL_URL,
    PMT_PRACTICALS_URL,
    TOPICS_BY_ID,
    infer_topic_from_text,
)
from agent.llm.base import ChatMessage, LLMProvider
from agent.prompts.examiner import build_examiner_system_prompt, build_examiner_user_prompt
from agent.rag.retriever import RetrievedChunk, format_rag_context, retrieve_context
from agent.tools.six_mark_rubric import SixMarkResult, calculate_six_mark_score
from agent.tools.units_sigfigs import AuditFlag, DeterministicAuditReport, audit_student_answer


@dataclass(frozen=True)
class MarkPointDecision:
    point_id: str
    awarded: bool
    criterion: str
    justification: str


@dataclass
class ExaminerGradeResult:
    marks_awarded: int
    marks_total: int
    command_word: str
    is_six_marker: bool
    topic_id: int | None
    subtopic_id: str | None
    core_practical_id: int | None
    breakdown: list[MarkPointDecision] = field(default_factory=list)
    six_mark_detail: SixMarkResult | None = None
    deterministic_flags: list[AuditFlag] = field(default_factory=list)
    pitfall_tags: list[str] = field(default_factory=list)
    examiner_summary: str = ""
    exam_english_rewrite: str = ""
    citations: list[RetrievedChunk] = field(default_factory=list)
    pmt_review_url: str = PMT_PORTAL_URL
    provider: str = ""
    model: str = ""


def _parse_json_safely(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    # Attempt to locate outermost JSON object
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
    return {}


class ExaminerGraderAgent:
    """Marks a student's answer strictly to Pearson Edexcel 9PH0 mark-scheme standards."""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm

    async def grade(
        self,
        *,
        conn: sqlite3.Connection,
        question: str,
        student_answer: str,
        marks_total: int,
        command_word: str = "Calculate",
        mark_scheme: str | None = None,
        topic_id: int | None = None,
        subtopic_id: str | None = None,
        core_practical_id: int | None = None,
        is_six_marker: bool = False,
    ) -> ExaminerGradeResult:
        if marks_total == 6 and ("*" in question or is_six_marker):
            is_six_marker = True
        if is_six_marker:
            marks_total = 6

        inferred_topic, inferred_sub = infer_topic_from_text(f"{question}\n{student_answer}")
        eff_topic = topic_id or inferred_topic
        eff_sub = subtopic_id or inferred_sub
        eff_cp = core_practical_id or infer_core_practical_from_text(question)

        # 1. Deterministic Edexcel pre-audit (units, s.f., Show-that +1 s.f., g=10, red-flags)
        audit_report: DeterministicAuditReport = audit_student_answer(
            question=question,
            student_answer=student_answer,
            command_word=command_word,
            is_six_marker=is_six_marker,
        )

        # 2. Dual-corpus RAG retrieval (Edexcel MS/ER + PMT Definitions/Topic MS)
        chunks = retrieve_context(
            conn,
            f"{command_word} {question}",
            top_k=6,
            corpus="all",
            topic_id=eff_topic,
            core_practical_id=eff_cp,
            mode="examiner",
        )
        rag_context = format_rag_context(chunks)

        # 3. LLM strict Examiner pass
        system_prompt = build_examiner_system_prompt(
            command_word=command_word,
            marks_total=marks_total,
            is_six_marker=is_six_marker,
            rag_context=rag_context,
        )
        user_prompt = build_examiner_user_prompt(
            question=question,
            student_answer=student_answer,
            marks_total=marks_total,
            command_word=command_word,
            is_six_marker=is_six_marker,
            mark_scheme=mark_scheme,
            audit_report=audit_report,
        )

        llm_resp = await self.llm.generate(
            [ChatMessage(role="user", content=user_prompt)],
            system_prompt=system_prompt,
            temperature=0.1,
            json_mode=True,
        )
        data = _parse_json_safely(llm_resp.content)

        # 4. Build breakdown & apply deterministic 9PH0 enforcement caps
        raw_breakdown = data.get("breakdown") or []
        breakdown: list[MarkPointDecision] = []
        for idx, item in enumerate(raw_breakdown, start=1):
            if not isinstance(item, dict):
                continue
            breakdown.append(
                MarkPointDecision(
                    point_id=str(item.get("point_id") or (f"IC{idx}" if is_six_marker else f"MP{idx}")),
                    awarded=bool(item.get("awarded", False)),
                    criterion=str(item.get("criterion") or f"Marking point {idx}"),
                    justification=str(item.get("justification") or ""),
                )
            )

        six_mark_detail: SixMarkResult | None = None
        if is_six_marker:
            ic_hit = data.get("six_mark_ic_points_hit")
            if ic_hit is None:
                ic_hit = sum(1 for b in breakdown if b.awarded)
            proposed_linkage = data.get("six_mark_linkage_proposed", 0) or 0
            six_mark_detail = calculate_six_mark_score(int(ic_hit), int(proposed_linkage))
            marks_awarded = six_mark_detail.total_mark
        else:
            if breakdown:
                marks_awarded = sum(1 for b in breakdown if b.awarded)
            else:
                marks_awarded = int(data.get("marks_awarded", 0))
            marks_awarded = max(0, min(marks_total, marks_awarded))

            # Enforce deterministic Edexcel penalties even if LLM was overly generous:
            # Missing unit (MS 2.1), insufficient 'Show that' s.f. (MS 3.2), premature 1 s.f. (MS 3.3),
            # g=10 penalty (MS 3.4), bald 'Show that' (MS 4.1), or missing conclusion on Deduce/Evaluate.
            hard_penalties = [f for f in audit_report.flags if f.severity == "penalty"]
            if hard_penalties:
                max_allowed = max(0, marks_total - min(len(hard_penalties), marks_total))
                # For a bald 'Show that' answer, official MS Note 4.1 awards 0
                if any(f.code == "show_that_no_working" for f in hard_penalties):
                    max_allowed = 0
                if marks_awarded > max_allowed:
                    excess = marks_awarded - max_allowed
                    marks_awarded = max_allowed
                    # Flip trailing awarded MPs to False with explicit deterministic justification
                    updated: list[MarkPointDecision] = list(breakdown)
                    for rev_idx in range(len(updated) - 1, -1, -1):
                        if excess <= 0:
                            break
                        if updated[rev_idx].awarded:
                            penalty_note = hard_penalties[0].message
                            updated[rev_idx] = MarkPointDecision(
                                point_id=updated[rev_idx].point_id,
                                awarded=False,
                                criterion=updated[rev_idx].criterion,
                                justification=f"Withheld by strict 9PH0 audit: {penalty_note}",
                            )
                            excess -= 1
                    breakdown = updated

        # Combine deterministic + LLM pitfall tags cleanly
        pitfall_tags: list[str] = list(audit_report.categories)
        for tag in data.get("extra_pitfall_tags") or []:
            tag_s = str(tag).strip()
            if tag_s and tag_s not in pitfall_tags:
                pitfall_tags.append(tag_s)

        if eff_cp is not None:
            pmt_url = PMT_PRACTICALS_URL
        elif eff_topic is not None and eff_topic in TOPICS_BY_ID:
            pmt_url = TOPICS_BY_ID[eff_topic].pmt_url
        else:
            pmt_url = PMT_PORTAL_URL

        summary = str(data.get("examiner_summary") or "").strip()
        if audit_report.flags and not summary:
            summary = " ".join(f.message for f in audit_report.flags)
        elif audit_report.flags and audit_report.flags[0].code not in summary.lower():
            # Ensure critical deterministic penalty is always visible in summary
            pen_msgs = [f.message for f in audit_report.flags if f.severity == "penalty"]
            if pen_msgs and pen_msgs[0][:25].lower() not in summary.lower():
                summary = f"{summary} [Deterministic 9PH0 check: {pen_msgs[0]}]".strip()

        rewrite = str(data.get("exam_english_rewrite") or "").strip()

        return ExaminerGradeResult(
            marks_awarded=marks_awarded,
            marks_total=marks_total,
            command_word=command_word,
            is_six_marker=is_six_marker,
            topic_id=eff_topic,
            subtopic_id=eff_sub,
            core_practical_id=eff_cp,
            breakdown=breakdown,
            six_mark_detail=six_mark_detail,
            deterministic_flags=audit_report.flags,
            pitfall_tags=pitfall_tags,
            examiner_summary=summary,
            exam_english_rewrite=rewrite,
            citations=chunks,
            pmt_review_url=pmt_url,
            provider=llm_resp.provider,
            model=llm_resp.model,
        )
