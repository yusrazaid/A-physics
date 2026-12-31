"""Core Practical (CP 01 - CP 16) & Paper 3 Lab Coach agent and drill generator."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Any

from agent.domain.core_practicals import (
    CORE_PRACTICALS_BY_ID,
    CorePracticalSpec,
    infer_core_practical_from_text,
)
from agent.llm.base import ChatMessage, LLMProvider
from agent.prompts.lab_coach import build_lab_coach_system_prompt
from agent.rag.retriever import RetrievedChunk, format_rag_context, retrieve_context


@dataclass
class LabCoachTurnResult:
    reply: str
    core_practical_id: int | None
    topic_id: int | None
    citations: list[RetrievedChunk] = field(default_factory=list)
    suggested_sim: str = "lab_graph"
    provider: str = ""
    model: str = ""


@dataclass(frozen=True)
class PracticalDrill:
    core_practical_id: int
    code: str
    title: str
    drill_type: str  # "design" | "uncertainty" | "graph"
    prompt: str
    marks: int
    pmt_url: str
    key_checklist: list[str]
    sample_dataset: dict[str, Any] | None = None


def generate_practical_drill(core_practical_id: int, drill_type: str = "design") -> PracticalDrill:
    """Create a targeted Paper 3 drill grounded in one of the 16 Core Practicals."""
    cp: CorePracticalSpec = CORE_PRACTICALS_BY_ID.get(core_practical_id, CORE_PRACTICALS_BY_ID[1])
    dtype = drill_type.strip().lower()

    if dtype == "uncertainty":
        datasets: dict[int, dict[str, Any]] = {
            2: {
                "formula": "rho = R * pi * d^2 / (4 * l)",
                "operation": "monomial",
                "constant_multiplier": 0.7853981634,
                "measurements": [
                    {"name": "R", "value": 4.82, "resolution": 0.01, "unit": "Ohm", "power": 1.0},
                    {"name": "d", "readings": [0.36, 0.38, 0.37], "resolution": 0.01, "unit": "mm", "power": 2.0},
                    {"name": "l", "value": 0.850, "resolution": 0.001, "two_end_reading": True, "unit": "m", "power": -1.0},
                ],
                "accepted_value": 4.9e-7,
            },
            1: {
                "formula": "g = 2 * h / t^2",
                "operation": "monomial",
                "constant_multiplier": 2.0,
                "measurements": [
                    {"name": "h", "value": 1.200, "resolution": 0.001, "two_end_reading": True, "unit": "m", "power": 1.0},
                    {"name": "t", "readings": [0.49, 0.51, 0.50], "resolution": 0.01, "unit": "s", "power": -2.0},
                ],
                "accepted_value": 9.81,
            },
        }
        ds = datasets.get(
            cp.id,
            {
                "formula": "y = a * b^2 / c",
                "operation": "monomial",
                "constant_multiplier": 1.0,
                "measurements": [
                    {"name": "a", "value": 12.4, "resolution": 0.1, "unit": "units", "power": 1.0},
                    {"name": "b", "readings": [2.14, 2.18, 2.16], "resolution": 0.01, "unit": "units", "power": 2.0},
                    {"name": "c", "value": 5.20, "resolution": 0.05, "unit": "units", "power": -1.0},
                ],
            },
        )
        return PracticalDrill(
            core_practical_id=cp.id,
            code=cp.code,
            title=cp.title,
            drill_type="uncertainty",
            prompt=(
                f"**{cp.code} Paper 3 Uncertainty Drill ({cp.title}):**\n"
                f"Using the provided sample lab data (`{ds['formula']}`), calculate:\n"
                "1. The percentage uncertainty in each individual quantity (applying half-resolution, two-end ruler rule, and half-range of repeats).\n"
                "2. The combined percentage uncertainty `%U` (to 2 s.f.) and identify the **dominant** source of uncertainty.\n"
                "3. A specific apparatus modification (naming instrument & resolution) to reduce that dominant uncertainty."
            ),
            marks=6,
            pmt_url=cp.pmt_url,
            key_checklist=[
                "Single reading uses +/- half resolution (2 x half-resolution for two-end ruler)",
                "Repeated readings use half the range: (max - min) / 2",
                "Squared/cubed variables multiply %U by the power (never square the %U)",
                "Final %U quoted to 1-2 s.f. and dominant uncertainty explicitly named",
            ],
            sample_dataset=ds,
        )

    if dtype == "graph":
        sample_points = [
            {"x": 0.20, "y": 0.042, "y_err": 0.004},
            {"x": 0.40, "y": 0.083, "y_err": 0.005},
            {"x": 0.60, "y": 0.121, "y_err": 0.006},
            {"x": 0.80, "y": 0.165, "y_err": 0.007},
            {"x": 1.00, "y": 0.202, "y_err": 0.008},
        ]
        return PracticalDrill(
            core_practical_id=cp.id,
            code=cp.code,
            title=cp.title,
            drill_type="graph",
            prompt=(
                f"**{cp.code} Paper 3 Graph & Error-Bar Drill ({cp.title}):**\n"
                f"Starting from $${cp.governing_equation}$$:\n"
                "1. Rearrange the equation into straight-line form $y = mx + c$ and state what should be plotted on each axis (with `quantity / unit`).\n"
                "2. Express the target physical constant in terms of the gradient $m$, and state the physical meaning of any non-zero $y$-intercept.\n"
                "3. Explain how to draw a worst acceptable line through error bars to determine the percentage uncertainty in your gradient."
            ),
            marks=6,
            pmt_url=cp.pmt_url,
            key_checklist=[
                f"Linear graph: {cp.linear_graph}",
                f"Gradient interpretation: {cp.gradient_meaning}",
                f"Intercept interpretation: {cp.intercept_meaning}",
                "Large gradient triangle (>50% of drawn line), coordinates read ON line of best fit",
            ],
            sample_dataset={"points": sample_points},
        )

    # Default: "design" critique drill
    return PracticalDrill(
        core_practical_id=cp.id,
        code=cp.code,
        title=cp.title,
        drill_type="design",
        prompt=(
            f"**{cp.code} Experimental Design & Method Evaluation ({cp.title}):**\n"
            "1. List the essential measuring instruments (with typical resolutions) and state the independent, dependent, and control variables.\n"
            f"2. Identify **one systematic error** and **one random error** specific to {cp.code}, and explain how each affects the final calculated result.\n"
            "3. State one specific methodological improvement and one specific safety precaution."
        ),
        marks=6,
        pmt_url=cp.pmt_url,
        key_checklist=[
            f"Apparatus: {', '.join(cp.apparatus[:3])}",
            f"Systematic error: {cp.systematic_errors[0]}",
            f"Improvement: {cp.improvements[0]}",
            f"Safety: {cp.safety[0]}",
        ],
    )


class LabCoachAgent:
    """Conversational Core Practical & Paper 3 coach."""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm

    async def respond(
        self,
        *,
        conn: sqlite3.Connection,
        history: list[ChatMessage],
        user_message: str,
        core_practical_id: int | None = None,
    ) -> LabCoachTurnResult:
        eff_cp = core_practical_id or infer_core_practical_from_text(
            " ".join([m.content for m in history[-2:]] + [user_message])
        )
        cp_spec = CORE_PRACTICALS_BY_ID.get(eff_cp) if eff_cp else None
        eff_topic = cp_spec.topic_id if cp_spec else 1

        chunks = retrieve_context(
            conn,
            user_message,
            top_k=5,
            corpus="all",
            topic_id=eff_topic,
            core_practical_id=eff_cp,
            mode="lab_coach",
        )
        rag_context = format_rag_context(chunks)
        system_prompt = build_lab_coach_system_prompt(
            core_practical_id=eff_cp,
            rag_context=rag_context,
        )

        messages = [*history, ChatMessage(role="user", content=user_message)]
        llm_resp = await self.llm.generate(messages, system_prompt=system_prompt, temperature=0.2)

        return LabCoachTurnResult(
            reply=llm_resp.content,
            core_practical_id=eff_cp,
            topic_id=eff_topic,
            citations=chunks,
            suggested_sim="lab_graph",
            provider=llm_resp.provider,
            model=llm_resp.model,
        )
