"""FastAPI application factory exposing all Edexcel 9PH0 AI Agent & PMT Mastery routes."""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from agent.config import PROJECT_ROOT, Settings, get_settings
from agent.domain.command_words import COMMAND_WORDS, SIX_MARK_RUBRIC_TABLE
from agent.domain.core_practicals import CORE_PRACTICALS
from agent.domain.formulae_9ph0 import (
    BOOKLET_FORMULAE_BY_TOPIC,
    NON_BOOKLET_MUST_KNOW,
    OFFICIAL_CONSTANTS,
)
from agent.domain.syllabus import (
    PAPER_METADATA,
    PMT_PORTAL_URL,
    PMT_PRACTICALS_URL,
    TOPICS,
    get_topics_by_paper,
)
from agent.llm.base import LLMProvider
from agent.llm.factory import create_llm_provider
from agent.modes.examiner_grader import ExaminerGraderAgent
from agent.modes.lab_coach import LabCoachAgent, generate_practical_drill
from agent.modes.socratic_tutor import SocraticTutorAgent
from agent.rag.indexer import discover_kb_files, ingest_knowledge_base
from agent.rag.parser import SUPPORTED_EXTENSIONS
from agent.rag.retriever import RetrievedChunk, retrieve_context
from agent.tools.graph_analysis import DataPoint, analyze_linear_graph
from agent.tools.uncertainty import MeasurementInput, propagate_uncertainty
from backend.db import get_connection, init_db
from backend.schemas import (
    AuditFlagOut,
    ChatTurnIn,
    ChatTurnOut,
    CitationOut,
    ExaminerGradeIn,
    ExaminerGradeOut,
    GraphAnalyzeIn,
    KBIngestIn,
    MarkPointOut,
    MasteryPatchIn,
    PracticalDrillIn,
    SessionCreateIn,
    SessionOut,
    SixMarkDetailOut,
    UncertaintyIn,
)
from backend.services.mastery_service import (
    get_mastery_dashboard,
    manual_override_mastery,
    record_examiner_attempt,
    update_entity_mastery,
)
from backend.services.session_service import (
    append_message,
    create_session,
    get_chat_history,
    get_session,
    get_session_messages,
    list_sessions,
    update_session_state,
)

FRONTEND_DIR = PROJECT_ROOT / "frontend"


def _serialize_citations(chunks: list[RetrievedChunk]) -> list[CitationOut]:
    return [
        CitationOut(
            chunk_id=c.chunk_id,
            citation=c.citation,
            source_corpus=c.source_corpus,
            doc_type=c.doc_type,
            file_name=c.file_name,
            page_number=c.page_number,
            score=c.score,
            excerpt=c.content[:260].replace("\n", " "),
        )
        for c in chunks
    ]


def create_app(
    settings: Settings | None = None,
    llm_provider: LLMProvider | None = None,
) -> FastAPI:
    """Build and wire the FastAPI app (supports test dependency injection)."""
    cfg = settings or get_settings()
    provider = llm_provider or create_llm_provider(cfg)

    socratic_agent = SocraticTutorAgent(provider)
    examiner_agent = ExaminerGraderAgent(provider)
    lab_coach_agent = LabCoachAgent(provider)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        cfg.edexcel_dir.mkdir(parents=True, exist_ok=True)
        cfg.pmt_dir.mkdir(parents=True, exist_ok=True)
        init_db(cfg.db_file)
        # Perform fast incremental scan of local drop-in folders on startup
        conn = get_connection(cfg.db_file)
        try:
            ingest_knowledge_base(conn, cfg.edexcel_dir, cfg.pmt_dir, force_reindex=False)
        finally:
            conn.close()
        yield

    app = FastAPI(
        title="Edexcel A-Level Physics (9PH0) AI Teacher & Examiner",
        version="1.0.0",
        description="Local-first Socratic Tutor, Strict Edexcel Examiner, Paper 3 Lab Coach, and PMT Mastery Tracker.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Ensure DB exists even if routes are called directly without lifespan context
    init_db(cfg.db_file)

    # ------------------------------------------------------------------
    # Health & Curriculum
    # ------------------------------------------------------------------
    @app.get("/api/health")
    def health() -> dict[str, Any]:
        conn = get_connection(cfg.db_file)
        try:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_docs,
                    SUM(CASE WHEN source_corpus = 'edexcel' THEN 1 ELSE 0 END) AS edexcel_docs,
                    SUM(CASE WHEN source_corpus = 'pmt' THEN 1 ELSE 0 END) AS pmt_docs
                FROM kb_documents
                """
            ).fetchone()
            chunks = conn.execute("SELECT COUNT(*) AS cnt FROM kb_chunks").fetchone()
        finally:
            conn.close()
        return {
            "status": "ok",
            "qualification": "Pearson Edexcel Level 3 Advanced GCE in Physics (9PH0)",
            "llm_provider": provider.provider_name,
            "llm_model": provider.model_name,
            "kb_docs_edexcel": int(row["edexcel_docs"] or 0),
            "kb_docs_pmt": int(row["pmt_docs"] or 0),
            "kb_chunks_total": int(chunks["cnt"] or 0),
            "db_ready": cfg.db_file.exists(),
        }

    @app.get("/api/curriculum")
    def curriculum(paper: int | None = Query(default=None, ge=1, le=3)) -> dict[str, Any]:
        selected_topics = get_topics_by_paper(paper) if paper else list(TOPICS)
        topics_payload = [
            {
                "id": t.id,
                "name": t.name,
                "spec_range": t.spec_range,
                "papers": list(t.papers),
                "pmt_url": t.pmt_url,
                "pmt_notes": list(t.pmt_notes),
                "core_practicals": list(t.core_practicals),
                "suggested_sim": t.suggested_sim,
                "booklet_formulae": BOOKLET_FORMULAE_BY_TOPIC.get(t.id, []),
                "non_booklet_formulae": NON_BOOKLET_MUST_KNOW.get(t.id, []),
                "subtopics": [
                    {
                        "id": st.id,
                        "name": st.name,
                        "pmt_question_packs": list(st.pmt_question_packs),
                    }
                    for st in t.subtopics
                ],
            }
            for t in selected_topics
        ]
        return {
            "qualification": "Pearson Edexcel A-Level Physics (9PH0)",
            "pmt_portal_url": PMT_PORTAL_URL,
            "pmt_practicals_url": PMT_PRACTICALS_URL,
            "papers": PAPER_METADATA,
            "topics": topics_payload,
            "core_practicals": [asdict(cp) for cp in CORE_PRACTICALS],
            "command_words": [asdict(cw) for cw in COMMAND_WORDS.values()],
            "six_mark_rubric": [
                {"ic_points": ic, "ic_mark": vals[0], "max_linkage": vals[1], "max_total": vals[2]}
                for ic, vals in sorted(SIX_MARK_RUBRIC_TABLE.items(), reverse=True)
            ],
            "constants": [asdict(c) for c in OFFICIAL_CONSTANTS],
        }

    # ------------------------------------------------------------------
    # Sessions & Multi-Mode Chat (Socratic Tutor / Paper 3 Lab Coach)
    # ------------------------------------------------------------------
    @app.post("/api/sessions", response_model=SessionOut)
    def post_session(body: SessionCreateIn) -> SessionOut:
        conn = get_connection(cfg.db_file)
        try:
            sess = create_session(
                conn,
                mode=body.mode,
                topic_id=body.topic_id,
                subtopic_id=body.subtopic_id,
                core_practical_id=body.core_practical_id,
            )
            return SessionOut(**sess)
        finally:
            conn.close()

    @app.get("/api/sessions")
    def get_sessions(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
        conn = get_connection(cfg.db_file)
        try:
            return {"sessions": list_sessions(conn, limit=limit)}
        finally:
            conn.close()

    @app.get("/api/sessions/{session_id}")
    def get_session_detail(session_id: str) -> dict[str, Any]:
        conn = get_connection(cfg.db_file)
        try:
            sess = get_session(conn, session_id)
            if sess is None:
                raise HTTPException(status_code=404, detail="Session not found")
            return {"session": sess, "messages": get_session_messages(conn, session_id)}
        finally:
            conn.close()

    @app.post("/api/chat", response_model=ChatTurnOut)
    async def post_chat(body: ChatTurnIn) -> ChatTurnOut:
        conn = get_connection(cfg.db_file)
        try:
            sess = get_session(conn, body.session_id)
            if sess is None:
                raise HTTPException(status_code=404, detail="Session not found")

            history = get_chat_history(conn, body.session_id)
            next_turn = int(sess["socratic_turn_count"]) + 1
            mode = str(sess["mode"])

            append_message(conn, session_id=body.session_id, role="user", content=body.message)

            if mode == "lab_coach":
                res = await lab_coach_agent.respond(
                    conn=conn,
                    history=history,
                    user_message=body.message,
                    core_practical_id=sess["core_practical_id"],
                )
                citations = _serialize_citations(res.citations)
                append_message(
                    conn,
                    session_id=body.session_id,
                    role="assistant",
                    content=res.reply,
                    citations=[c.model_dump() for c in citations],
                    metadata={"mode": "lab_coach", "core_practical_id": res.core_practical_id},
                )
                update_session_state(
                    conn,
                    session_id=body.session_id,
                    socratic_state=str(sess["socratic_state"]),
                    turn_count=next_turn,
                    hint_level=0,
                    topic_id=res.topic_id,
                    core_practical_id=res.core_practical_id,
                )
                return ChatTurnOut(
                    session_id=body.session_id,
                    mode="lab_coach",
                    reply=res.reply,
                    socratic_state=str(sess["socratic_state"]),
                    turn_count=next_turn,
                    hint_level=0,
                    topic_id=res.topic_id,
                    core_practical_id=res.core_practical_id,
                    citations=citations,
                    suggested_sim=res.suggested_sim,
                    guard_triggered=False,
                    provider=res.provider,
                    model=res.model,
                )

            # Default: Socratic Tutor Mode
            s_res = await socratic_agent.respond(
                conn=conn,
                history=history,
                user_message=body.message,
                current_state=str(sess["socratic_state"]),
                turn_count=next_turn,
                hint_level=int(sess["hint_level"]),
                topic_id=sess["topic_id"],
                allow_reveal=body.allow_reveal,
            )
            citations = _serialize_citations(s_res.citations)
            append_message(
                conn,
                session_id=body.session_id,
                role="assistant",
                content=s_res.reply,
                citations=[c.model_dump() for c in citations],
                metadata={
                    "mode": "socratic",
                    "previous_state": s_res.previous_state,
                    "next_state": s_res.next_state,
                    "guard_triggered": s_res.guard_triggered,
                },
            )
            update_session_state(
                conn,
                session_id=body.session_id,
                socratic_state=s_res.next_state,
                turn_count=next_turn,
                hint_level=s_res.hint_level,
                topic_id=s_res.topic_id,
                subtopic_id=s_res.subtopic_id,
            )
            # Award incremental mastery credit when student reaches Step 4 verification
            if s_res.next_state == "STEP_4_VERIFY" and s_res.topic_id:
                assist = 0.50 if body.allow_reveal else 0.85
                update_entity_mastery(
                    conn,
                    entity_type="topic",
                    entity_id=str(s_res.topic_id),
                    marks_awarded=4,
                    marks_total=5,
                    assist_factor=assist,
                )
                if s_res.subtopic_id:
                    update_entity_mastery(
                        conn,
                        entity_type="subtopic",
                        entity_id=s_res.subtopic_id,
                        marks_awarded=4,
                        marks_total=5,
                        assist_factor=assist,
                    )
                conn.commit()

            return ChatTurnOut(
                session_id=body.session_id,
                mode="socratic",
                reply=s_res.reply,
                socratic_state=s_res.next_state,
                turn_count=next_turn,
                hint_level=s_res.hint_level,
                topic_id=s_res.topic_id,
                subtopic_id=s_res.subtopic_id,
                core_practical_id=sess["core_practical_id"],
                citations=citations,
                suggested_sim=s_res.suggested_sim,
                guard_triggered=s_res.guard_triggered,
                provider=s_res.provider,
                model=s_res.model,
            )
        finally:
            conn.close()

    @app.post("/api/chat/stream")
    async def post_chat_stream(body: ChatTurnIn) -> StreamingResponse:
        """SSE streaming wrapper that executes guarded Socratic / Lab Coach turn then streams chunks."""
        result = await post_chat(body)

        async def event_gen() -> AsyncIterator[str]:
            tokens = result.reply.split(" ")
            for idx, tok in enumerate(tokens):
                chunk = tok + ("" if idx == len(tokens) - 1 else " ")
                yield f"event: token\ndata: {json.dumps({'token': chunk})}\n\n"
            yield f"event: done\ndata: {result.model_dump_json()}\n\n"

        return StreamingResponse(event_gen(), media_type="text/event-stream")

    # ------------------------------------------------------------------
    # Strict Edexcel Examiner Mode
    # ------------------------------------------------------------------
    @app.post("/api/examiner/grade", response_model=ExaminerGradeOut)
    async def post_examiner_grade(body: ExaminerGradeIn) -> ExaminerGradeOut:
        conn = get_connection(cfg.db_file)
        try:
            res = await examiner_agent.grade(
                conn=conn,
                question=body.question,
                student_answer=body.student_answer,
                marks_total=body.marks_total,
                command_word=body.command_word,
                mark_scheme=body.mark_scheme,
                topic_id=body.topic_id,
                subtopic_id=body.subtopic_id,
                core_practical_id=body.core_practical_id,
                is_six_marker=body.is_six_marker,
            )
            citations = _serialize_citations(res.citations)
            out = ExaminerGradeOut(
                marks_awarded=res.marks_awarded,
                marks_total=res.marks_total,
                percentage=round((res.marks_awarded / max(1, res.marks_total)) * 100.0, 1),
                command_word=res.command_word,
                is_six_marker=res.is_six_marker,
                topic_id=res.topic_id,
                subtopic_id=res.subtopic_id,
                core_practical_id=res.core_practical_id,
                breakdown=[MarkPointOut(**asdict(b)) for b in res.breakdown],
                six_mark_detail=(
                    SixMarkDetailOut(**asdict(res.six_mark_detail))
                    if res.six_mark_detail
                    else None
                ),
                deterministic_flags=[AuditFlagOut(**asdict(f)) for f in res.deterministic_flags],
                pitfall_tags=res.pitfall_tags,
                examiner_summary=res.examiner_summary,
                exam_english_rewrite=res.exam_english_rewrite,
                citations=citations,
                pmt_review_url=res.pmt_review_url,
                provider=res.provider,
                model=res.model,
            )
            record_examiner_attempt(
                conn,
                session_id=body.session_id,
                topic_id=res.topic_id,
                subtopic_id=res.subtopic_id,
                core_practical_id=res.core_practical_id,
                command_word=res.command_word,
                marks_awarded=res.marks_awarded,
                marks_total=res.marks_total,
                is_six_marker=res.is_six_marker,
                verdict_dict=out.model_dump(),
                pitfall_tags=res.pitfall_tags,
                flag_details=[(f.category, f.message) for f in res.deterministic_flags],
            )
            return out
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Core Practicals & Paper 3 Lab Tools
    # ------------------------------------------------------------------
    @app.post("/api/practicals/drill")
    def post_practical_drill(body: PracticalDrillIn) -> dict[str, Any]:
        drill = generate_practical_drill(body.core_practical_id, body.drill_type)
        return asdict(drill)

    @app.post("/api/practicals/uncertainty")
    def post_uncertainty(body: UncertaintyIn) -> dict[str, Any]:
        try:
            inputs = [MeasurementInput(**m.model_dump()) for m in body.measurements]
            result = propagate_uncertainty(
                operation=body.operation,
                measurements=inputs,
                constant_multiplier=body.constant_multiplier,
                accepted_value=body.accepted_value,
            )
            return asdict(result)
        except (ValueError, ZeroDivisionError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/practicals/graph-analyze")
    def post_graph_analyze(body: GraphAnalyzeIn) -> dict[str, Any]:
        try:
            pts = [DataPoint(**p.model_dump()) for p in body.points]
            res = analyze_linear_graph(pts)
            return asdict(res)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # PMT-Aligned Mastery Tracker
    # ------------------------------------------------------------------
    @app.get("/api/mastery")
    def get_mastery() -> dict[str, Any]:
        conn = get_connection(cfg.db_file)
        try:
            return get_mastery_dashboard(conn)
        finally:
            conn.close()

    @app.patch("/api/mastery/{entity_type}/{entity_id}")
    def patch_mastery(entity_type: str, entity_id: str, body: MasteryPatchIn) -> dict[str, Any]:
        if entity_type not in ("topic", "subtopic", "core_practical"):
            raise HTTPException(status_code=400, detail="Invalid entity_type")
        conn = get_connection(cfg.db_file)
        try:
            return manual_override_mastery(
                conn,
                entity_type=entity_type,
                entity_id=entity_id,
                mastery_score=body.mastery_score,
                status=body.status,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Local Knowledge Base (Edexcel + PMT Drop-In RAG)
    # ------------------------------------------------------------------
    @app.get("/api/kb/status")
    def get_kb_status() -> dict[str, Any]:
        conn = get_connection(cfg.db_file)
        try:
            indexed_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT id, file_name, file_path, source_corpus, doc_type,
                           topic_id, core_practical_id, paper, year, page_count, indexed_at
                    FROM kb_documents
                    ORDER BY source_corpus, file_name
                    """
                ).fetchall()
            ]
            chunks_row = conn.execute("SELECT COUNT(*) AS cnt FROM kb_chunks").fetchone()
        finally:
            conn.close()

        disk_files = discover_kb_files(cfg.edexcel_dir, cfg.pmt_dir)
        indexed_paths = {str(r["file_path"]) for r in indexed_rows}
        unindexed = [
            {"file_name": p.name, "source_corpus": corpus}
            for p, corpus in disk_files
            if str(p.resolve()) not in indexed_paths
        ]
        return {
            "edexcel_dir": str(cfg.edexcel_dir),
            "pmt_dir": str(cfg.pmt_dir),
            "edexcel_files": [r for r in indexed_rows if r["source_corpus"] == "edexcel"],
            "pmt_files": [r for r in indexed_rows if r["source_corpus"] == "pmt"],
            "indexed_chunks": int(chunks_row["cnt"] or 0),
            "unindexed_files": unindexed,
            "unindexed_count": len(unindexed),
        }

    @app.post("/api/kb/ingest")
    def post_kb_ingest(body: KBIngestIn) -> dict[str, Any]:
        conn = get_connection(cfg.db_file)
        try:
            summary = ingest_knowledge_base(
                conn,
                cfg.edexcel_dir,
                cfg.pmt_dir,
                force_reindex=body.force_reindex,
            )
            return asdict(summary)
        finally:
            conn.close()

    @app.post("/api/kb/upload")
    async def post_kb_upload(
        corpus: Annotated[str, Form()],
        file: Annotated[UploadFile, File()],
    ) -> dict[str, Any]:
        """Save a local PDF/MD/TXT into git-ignored knowledge_base/<corpus>/ and index immediately."""
        if corpus not in ("edexcel", "pmt"):
            raise HTTPException(status_code=400, detail="corpus must be 'edexcel' or 'pmt'")
        raw_name = Path(file.filename or "upload.pdf").name
        safe_name = re.sub(r"[^A-Za-z0-9._ -]", "_", raw_name).strip()
        ext = Path(safe_name).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
            )
        target_dir = cfg.edexcel_dir if corpus == "edexcel" else cfg.pmt_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / safe_name
        content = await file.read()
        target_path.write_bytes(content)

        conn = get_connection(cfg.db_file)
        try:
            summary = ingest_knowledge_base(conn, cfg.edexcel_dir, cfg.pmt_dir, force_reindex=False)
            return {"saved_file": safe_name, "corpus": corpus, "ingest": asdict(summary)}
        finally:
            conn.close()

    @app.get("/api/kb/search")
    def get_kb_search(
        q: str = Query(min_length=2),
        corpus: Literal["all", "edexcel", "pmt"] = "all",
        topic_id: int | None = Query(default=None, ge=1, le=13),
        core_practical_id: int | None = Query(default=None, ge=1, le=16),
        top_k: int = Query(default=6, ge=1, le=20),
    ) -> dict[str, Any]:
        conn = get_connection(cfg.db_file)
        try:
            chunks = retrieve_context(
                conn,
                q,
                top_k=top_k,
                corpus=corpus,
                topic_id=topic_id,
                core_practical_id=core_practical_id,
                include_seed_fallback=True,
            )
            return {
                "query": q,
                "corpus": corpus,
                "results": [c.model_dump() for c in _serialize_citations(chunks)],
            }
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Frontend Static Assets
    # ------------------------------------------------------------------
    if FRONTEND_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

        @app.get("/", include_in_schema=False)
        def serve_index() -> FileResponse:
            return FileResponse(str(FRONTEND_DIR / "index.html"))

    return app


app = create_app()
