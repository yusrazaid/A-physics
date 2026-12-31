"""Hybrid dual-corpus RAG retriever (SQLite FTS5 BM25 + TF Cosine + RRF + Corpus Balancing)."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from agent.domain.core_practicals import CORE_PRACTICALS_BY_ID
from agent.domain.syllabus import TOPICS_BY_ID
from agent.rag.chunker import build_tf_vector, cosine_similarity, tokenize


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: int
    content: str
    score: float
    source_corpus: str  # "edexcel" | "pmt" | "seed"
    doc_type: str
    file_name: str
    page_number: int
    topic_id: int | None
    core_practical_id: int | None

    @property
    def citation(self) -> str:
        label = self.source_corpus.upper() if self.source_corpus == "pmt" else self.source_corpus.title()
        return f"[{label}: {self.file_name} p.{self.page_number}]"


_MODE_DOC_BOOSTS: dict[str, dict[str, float]] = {
    "socratic": {
        "pmt_detailed_notes": 0.015,
        "pmt_key_points": 0.012,
        "pmt_definitions": 0.012,
        "formula_booklet": 0.012,
        "specification": 0.010,
    },
    "examiner": {
        "mark_scheme": 0.020,
        "examiner_report": 0.018,
        "pmt_topic_ms": 0.016,
        "pmt_definitions": 0.012,
        "specification": 0.010,
    },
    "lab_coach": {
        "pmt_practical_notes": 0.020,
        "practical_guide": 0.018,
        "examiner_report": 0.015,
        "mark_scheme": 0.014,
    },
}


def _build_fts_query(query: str) -> str:
    tokens = tokenize(query)[:14]
    if not tokens:
        return ""
    escaped = ['"' + t.replace('"', "") + '"' for t in tokens]
    return " OR ".join(escaped)


def retrieve_context(
    conn: sqlite3.Connection,
    query: str,
    *,
    top_k: int = 6,
    corpus: str = "all",  # "all" | "edexcel" | "pmt"
    topic_id: int | None = None,
    core_practical_id: int | None = None,
    mode: str = "socratic",
    include_seed_fallback: bool = True,
) -> list[RetrievedChunk]:
    """Retrieve grounded excerpts using FTS5 BM25 + TF Cosine Similarity fused via RRF."""
    q_vec = build_tf_vector(query)
    fts_query = _build_fts_query(query)

    # 1. Lexical BM25 candidates from FTS5
    bm25_ranks: dict[int, int] = {}
    if fts_query:
        sql = """
            SELECT kb_chunks_fts.rowid AS chunk_id, bm25(kb_chunks_fts) AS rank_score
            FROM kb_chunks_fts
            JOIN kb_chunks ON kb_chunks.id = kb_chunks_fts.rowid
            JOIN kb_documents ON kb_documents.id = kb_chunks.document_id
            WHERE kb_chunks_fts MATCH ?
        """
        params: list[object] = [fts_query]
        if corpus in ("edexcel", "pmt"):
            sql += " AND kb_documents.source_corpus = ?"
            params.append(corpus)
        sql += " ORDER BY rank_score LIMIT 40"
        try:
            for rank_idx, row in enumerate(conn.execute(sql, params).fetchall(), start=1):
                bm25_ranks[int(row["chunk_id"])] = rank_idx
        except sqlite3.OperationalError:
            pass

    # 2. Vector cosine candidates across indexed chunks (filtered by corpus if requested)
    chunk_sql = """
        SELECT
            c.id, c.content, c.page_number, c.vector_json,
            d.source_corpus, d.doc_type, d.file_name, d.topic_id, d.core_practical_id
        FROM kb_chunks c
        JOIN kb_documents d ON d.id = c.document_id
    """
    chunk_params: list[object] = []
    if corpus in ("edexcel", "pmt"):
        chunk_sql += " WHERE d.source_corpus = ?"
        chunk_params.append(corpus)

    all_rows = conn.execute(chunk_sql, chunk_params).fetchall()
    cosine_scored: list[tuple[int, float]] = []
    row_map: dict[int, sqlite3.Row] = {}
    for row in all_rows:
        cid = int(row["id"])
        row_map[cid] = row
        vec = json.loads(row["vector_json"] or "{}")
        sim = cosine_similarity(q_vec, vec)
        if sim > 0.0 or cid in bm25_ranks:
            cosine_scored.append((cid, sim))

    cosine_scored.sort(key=lambda item: item[1], reverse=True)
    vec_ranks = {cid: idx for idx, (cid, sim) in enumerate(cosine_scored[:40], start=1) if sim > 0}

    # 3. Reciprocal Rank Fusion + metadata boosts
    candidate_ids = set(bm25_ranks.keys()) | set(vec_ranks.keys())
    mode_boosts = _MODE_DOC_BOOSTS.get(mode, {})
    scored_chunks: list[RetrievedChunk] = []

    for cid in candidate_ids:
        row = row_map.get(cid)
        if row is None:
            continue
        score = 0.0
        if cid in bm25_ranks:
            score += 1.0 / (60.0 + bm25_ranks[cid])
        if cid in vec_ranks:
            score += 1.0 / (60.0 + vec_ranks[cid])

        row_topic = row["topic_id"]
        row_cp = row["core_practical_id"]
        doc_type = str(row["doc_type"])
        if topic_id is not None and row_topic == topic_id:
            score += 0.015
        if core_practical_id is not None and row_cp == core_practical_id:
            score += 0.025
        score += mode_boosts.get(doc_type, 0.0)

        scored_chunks.append(
            RetrievedChunk(
                chunk_id=cid,
                content=str(row["content"]),
                score=round(score, 5),
                source_corpus=str(row["source_corpus"]),
                doc_type=doc_type,
                file_name=str(row["file_name"]),
                page_number=int(row["page_number"]),
                topic_id=int(row_topic) if row_topic is not None else None,
                core_practical_id=int(row_cp) if row_cp is not None else None,
            )
        )

    scored_chunks.sort(key=lambda c: c.score, reverse=True)

    # 4. Dual-corpus balancing when searching across both Edexcel & PMT
    selected: list[RetrievedChunk] = []
    if corpus == "all" and scored_chunks and top_k >= 2:
        edexcel_hits = [c for c in scored_chunks if c.source_corpus == "edexcel"]
        pmt_hits = [c for c in scored_chunks if c.source_corpus == "pmt"]
        if edexcel_hits and pmt_hits:
            half = max(1, top_k // 2)
            selected.extend(edexcel_hits[:half])
            selected.extend(pmt_hits[: top_k - len(selected)])
            selected_ids = {c.chunk_id for c in selected}
            for c in scored_chunks:
                if len(selected) >= top_k:
                    break
                if c.chunk_id not in selected_ids:
                    selected.append(c)
                    selected_ids.add(c.chunk_id)
            selected.sort(key=lambda c: c.score, reverse=True)
            return selected[:top_k]

    selected = scored_chunks[:top_k]
    if selected or not include_seed_fallback:
        return selected

    # 5. Built-in domain seed fallback when no PDFs have been dropped in yet
    return _seed_fallback_chunks(topic_id=topic_id, core_practical_id=core_practical_id)


def _seed_fallback_chunks(
    *,
    topic_id: int | None,
    core_practical_id: int | None,
) -> list[RetrievedChunk]:
    chunks: list[RetrievedChunk] = []
    if core_practical_id is not None and core_practical_id in CORE_PRACTICALS_BY_ID:
        cp = CORE_PRACTICALS_BY_ID[core_practical_id]
        chunks.append(
            RetrievedChunk(
                chunk_id=-cp.id,
                content=(
                    f"{cp.code}: {cp.title}. Apparatus: {', '.join(cp.apparatus)}. "
                    f"Equation: {cp.governing_equation}. Graph: {cp.linear_graph}. "
                    f"Systematic errors: {'; '.join(cp.systematic_errors)}. "
                    f"Improvements: {'; '.join(cp.improvements)}."
                ),
                score=0.01,
                source_corpus="seed",
                doc_type="core_practical_reference",
                file_name="Built-in 9PH0 Core Practicals Guide",
                page_number=cp.id,
                topic_id=cp.topic_id,
                core_practical_id=cp.id,
            )
        )
    if topic_id is not None and topic_id in TOPICS_BY_ID:
        t = TOPICS_BY_ID[topic_id]
        sub_names = "; ".join(st.name for st in t.subtopics)
        chunks.append(
            RetrievedChunk(
                chunk_id=-100 - t.id,
                content=(
                    f"Topic {t.id}: {t.name} (Spec items {t.spec_range}; Papers {list(t.papers)}). "
                    f"PMT Sub-topics: {sub_names}. PMT URL: {t.pmt_url}"
                ),
                score=0.01,
                source_corpus="seed",
                doc_type="syllabus_reference",
                file_name="Built-in 9PH0 & PMT Syllabus Map",
                page_number=t.id,
                topic_id=t.id,
                core_practical_id=None,
            )
        )
    return chunks


def format_rag_context(chunks: list[RetrievedChunk]) -> str:
    """Format retrieved chunks into a clean grounded prompt block with citations."""
    if not chunks:
        return "No local Edexcel/PMT PDF excerpts retrieved for this query."
    lines = ["=== GROUNDED LOCAL KNOWLEDGE BASE EXCERPTS (EDEXCEL & PMT) ==="]
    for idx, ch in enumerate(chunks, start=1):
        snippet = ch.content[:750].replace("\n", " ")
        lines.append(f"[{idx}] {ch.citation} ({ch.doc_type}): {snippet}")
    return "\n".join(lines)
