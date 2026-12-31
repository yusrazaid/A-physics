"""Pydantic v2 API request and response models."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class CitationOut(BaseModel):
    chunk_id: int
    citation: str
    source_corpus: str
    doc_type: str
    file_name: str
    page_number: int
    score: float
    excerpt: str


class SessionCreateIn(BaseModel):
    mode: Literal["socratic", "examiner", "lab_coach"] = "socratic"
    topic_id: int | None = Field(default=None, ge=1, le=13)
    subtopic_id: str | None = None
    core_practical_id: int | None = Field(default=None, ge=1, le=16)


class SessionOut(BaseModel):
    session_id: str
    mode: str
    topic_id: int | None = None
    subtopic_id: str | None = None
    core_practical_id: int | None = None
    socratic_state: str
    socratic_turn_count: int
    hint_level: int
    created_at: str
    updated_at: str


class ChatTurnIn(BaseModel):
    session_id: str
    message: str = Field(min_length=1, max_length=8000)
    allow_reveal: bool = False


class ChatTurnOut(BaseModel):
    session_id: str
    mode: str
    reply: str
    socratic_state: str
    turn_count: int
    hint_level: int
    topic_id: int | None = None
    subtopic_id: str | None = None
    core_practical_id: int | None = None
    citations: list[CitationOut] = Field(default_factory=list)
    suggested_sim: str | None = None
    guard_triggered: bool = False
    provider: str
    model: str


class ExaminerGradeIn(BaseModel):
    question: str = Field(min_length=5, max_length=6000)
    student_answer: str = Field(min_length=1, max_length=8000)
    marks_total: int = Field(default=3, ge=1, le=12)
    command_word: str = "Calculate"
    mark_scheme: str | None = None
    topic_id: int | None = Field(default=None, ge=1, le=13)
    subtopic_id: str | None = None
    core_practical_id: int | None = Field(default=None, ge=1, le=16)
    is_six_marker: bool = False
    session_id: str | None = None


class MarkPointOut(BaseModel):
    point_id: str
    awarded: bool
    criterion: str
    justification: str


class SixMarkDetailOut(BaseModel):
    ic_points_hit: int
    ic_mark: int
    max_linkage_allowed: int
    linkage_mark_awarded: int
    total_mark: int
    explanation: str


class AuditFlagOut(BaseModel):
    code: str
    category: str
    severity: str
    message: str
    fix: str


class ExaminerGradeOut(BaseModel):
    marks_awarded: int
    marks_total: int
    percentage: float
    command_word: str
    is_six_marker: bool
    topic_id: int | None = None
    subtopic_id: str | None = None
    core_practical_id: int | None = None
    breakdown: list[MarkPointOut]
    six_mark_detail: SixMarkDetailOut | None = None
    deterministic_flags: list[AuditFlagOut]
    pitfall_tags: list[str]
    examiner_summary: str
    exam_english_rewrite: str
    citations: list[CitationOut]
    pmt_review_url: str
    provider: str
    model: str


class PracticalDrillIn(BaseModel):
    core_practical_id: int = Field(default=1, ge=1, le=16)
    drill_type: Literal["design", "uncertainty", "graph"] = "design"


class MeasurementIn(BaseModel):
    name: str
    unit: str = ""
    value: float | None = None
    readings: list[float] = Field(default_factory=list)
    resolution: float | None = None
    abs_uncertainty: float | None = None
    two_end_reading: bool = False
    power: float = 1.0


class UncertaintyIn(BaseModel):
    operation: Literal["add", "subtract", "multiply", "divide", "power", "monomial"] = "monomial"
    measurements: list[MeasurementIn]
    constant_multiplier: float = 1.0
    accepted_value: float | None = None


class GraphPointIn(BaseModel):
    x: float
    y: float
    y_err: float = 0.0
    x_err: float = 0.0


class GraphAnalyzeIn(BaseModel):
    points: list[GraphPointIn] = Field(min_length=2)


class MasteryPatchIn(BaseModel):
    mastery_score: float | None = Field(default=None, ge=0.0, le=100.0)
    status: Literal["not_started", "developing", "proficient", "exam_ready"] | None = None


class KBIngestIn(BaseModel):
    force_reindex: bool = False


class GenericDictOut(BaseModel):
    data: dict[str, Any]
