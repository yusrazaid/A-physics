"""Incremental SHA-256 PDF ingestion indexer for /knowledge_base/edexcel/ and /knowledge_base/pmt/."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from agent.rag.chunker import chunk_pages
from agent.rag.parser import SUPPORTED_EXTENSIONS, compute_sha256, parse_local_file


@dataclass
class IngestSummary:
    added: int = 0
    updated: int = 0
    skipped: int = 0
    removed: int = 0
    failed: list[str] = field(default_factory=list)
    total_documents: int = 0
    total_chunks: int = 0
    edexcel_documents: int = 0
    pmt_documents: int = 0


def discover_kb_files(edexcel_dir: Path, pmt_dir: Path) -> list[tuple[Path, str]]:
    """Return sorted list of (file_path, source_corpus) across both drop-in folders."""
    found: list[tuple[Path, str]] = []
    for folder, corpus in ((edexcel_dir, "edexcel"), (pmt_dir, "pmt")):
        if not folder.exists():
            continue
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
                found.append((path, corpus))
    return found


def ingest_knowledge_base(
    conn: sqlite3.Connection,
    edexcel_dir: Path,
    pmt_dir: Path,
    *,
    force_reindex: bool = False,
) -> IngestSummary:
    """Incrementally index PDFs/MDs/TXTs from edexcel/ and pmt/ into SQLite FTS5 + vector storage."""
    summary = IngestSummary()
    discovered = discover_kb_files(edexcel_dir, pmt_dir)
    active_paths = {str(p.resolve()) for p, _ in discovered}

    # Remove stale documents whose source files were deleted locally
    existing_rows = conn.execute("SELECT id, file_path, sha256 FROM kb_documents").fetchall()
    existing_by_path: dict[str, tuple[int, str]] = {}
    for row in existing_rows:
        doc_id, fpath, sha = int(row["id"]), str(row["file_path"]), str(row["sha256"])
        if fpath not in active_paths:
            _delete_document(conn, doc_id)
            summary.removed += 1
        else:
            existing_by_path[fpath] = (doc_id, sha)

    now_iso = datetime.now(UTC).isoformat()

    for path, corpus in discovered:
        resolved = str(path.resolve())
        try:
            current_sha = compute_sha256(path)
            existing = existing_by_path.get(resolved)
            if existing is not None and not force_reindex and existing[1] == current_sha:
                summary.skipped += 1
                continue

            parsed = parse_local_file(path, source_corpus=corpus)
            chunks = chunk_pages(parsed.pages)

            if existing is not None:
                _delete_document(conn, existing[0])
                summary.updated += 1
            else:
                summary.added += 1

            cur = conn.execute(
                """
                INSERT INTO kb_documents (
                    file_path, file_name, sha256, source_corpus, doc_type,
                    topic_id, core_practical_id, paper, year, page_count, indexed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    parsed.file_path,
                    parsed.file_name,
                    parsed.sha256,
                    parsed.source_corpus,
                    parsed.doc_type,
                    parsed.topic_id,
                    parsed.core_practical_id,
                    parsed.paper,
                    parsed.year,
                    len(parsed.pages),
                    now_iso,
                ),
            )
            doc_id = int(cur.lastrowid or 0)

            for chunk in chunks:
                meta = {
                    "source_corpus": parsed.source_corpus,
                    "doc_type": parsed.doc_type,
                    "file_name": parsed.file_name,
                    "topic_id": parsed.topic_id,
                    "core_practical_id": parsed.core_practical_id,
                    "paper": parsed.paper,
                    "year": parsed.year,
                }
                c_cur = conn.execute(
                    """
                    INSERT INTO kb_chunks (
                        document_id, chunk_index, page_number, content, vector_json, metadata_json
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        doc_id,
                        chunk.chunk_index,
                        chunk.page_number,
                        chunk.content,
                        json.dumps(chunk.tf_vector),
                        json.dumps(meta),
                    ),
                )
                chunk_id = int(c_cur.lastrowid or 0)
                conn.execute(
                    "INSERT INTO kb_chunks_fts (rowid, content, file_name, source_corpus, doc_type) VALUES (?, ?, ?, ?, ?)",
                    (chunk_id, chunk.content, parsed.file_name, parsed.source_corpus, parsed.doc_type),
                )
        except Exception as exc:
            summary.failed.append(f"{path.name}: {exc}")

    conn.commit()

    counts = conn.execute(
        """
        SELECT
            COUNT(*) AS total_docs,
            SUM(CASE WHEN source_corpus = 'edexcel' THEN 1 ELSE 0 END) AS edexcel_docs,
            SUM(CASE WHEN source_corpus = 'pmt' THEN 1 ELSE 0 END) AS pmt_docs
        FROM kb_documents
        """
    ).fetchone()
    chunk_count = conn.execute("SELECT COUNT(*) AS cnt FROM kb_chunks").fetchone()

    summary.total_documents = int(counts["total_docs"] or 0)
    summary.edexcel_documents = int(counts["edexcel_docs"] or 0)
    summary.pmt_documents = int(counts["pmt_docs"] or 0)
    summary.total_chunks = int(chunk_count["cnt"] or 0)
    return summary


def _delete_document(conn: sqlite3.Connection, doc_id: int) -> None:
    chunk_ids = [
        int(r["id"])
        for r in conn.execute("SELECT id FROM kb_chunks WHERE document_id = ?", (doc_id,)).fetchall()
    ]
    for cid in chunk_ids:
        conn.execute("DELETE FROM kb_chunks_fts WHERE rowid = ?", (cid,))
    conn.execute("DELETE FROM kb_chunks WHERE document_id = ?", (doc_id,))
    conn.execute("DELETE FROM kb_documents WHERE id = ?", (doc_id,))
