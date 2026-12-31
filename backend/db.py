"""SQLite database initialization, FTS5 setup, and Edexcel 9PH0 / PMT syllabus seeding."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from agent.domain.core_practicals import CORE_PRACTICALS
from agent.domain.syllabus import TOPICS

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    papers_json TEXT NOT NULL,
    spec_range TEXT NOT NULL,
    pmt_url TEXT NOT NULL,
    suggested_sim TEXT
);

CREATE TABLE IF NOT EXISTS subtopics (
    id TEXT PRIMARY KEY,
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    pmt_question_packs_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS core_practicals (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    pmt_url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS mastery_records (
    entity_type TEXT NOT NULL CHECK(entity_type IN ('topic', 'subtopic', 'core_practical')),
    entity_id TEXT NOT NULL,
    mastery_score REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'not_started'
        CHECK(status IN ('not_started', 'developing', 'proficient', 'exam_ready')),
    attempts_count INTEGER NOT NULL DEFAULT 0,
    marks_earned_total INTEGER NOT NULL DEFAULT 0,
    marks_possible_total INTEGER NOT NULL DEFAULT 0,
    last_practised_at TEXT,
    PRIMARY KEY (entity_type, entity_id)
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    mode TEXT NOT NULL CHECK(mode IN ('socratic', 'examiner', 'lab_coach')),
    topic_id INTEGER REFERENCES topics(id),
    subtopic_id TEXT REFERENCES subtopics(id),
    core_practical_id INTEGER REFERENCES core_practicals(id),
    socratic_state TEXT NOT NULL DEFAULT 'STEP_1_INTUITION',
    socratic_turn_count INTEGER NOT NULL DEFAULT 0,
    hint_level INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    citations_json TEXT NOT NULL DEFAULT '[]',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS examiner_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT REFERENCES sessions(id) ON DELETE SET NULL,
    topic_id INTEGER REFERENCES topics(id),
    subtopic_id TEXT REFERENCES subtopics(id),
    core_practical_id INTEGER REFERENCES core_practicals(id),
    command_word TEXT NOT NULL,
    marks_awarded INTEGER NOT NULL,
    marks_total INTEGER NOT NULL,
    is_six_marker INTEGER NOT NULL DEFAULT 0,
    verdict_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pitfall_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER REFERENCES examiner_attempts(id) ON DELETE CASCADE,
    topic_id INTEGER REFERENCES topics(id),
    category TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS kb_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path TEXT NOT NULL UNIQUE,
    file_name TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    source_corpus TEXT NOT NULL CHECK(source_corpus IN ('edexcel', 'pmt')),
    doc_type TEXT NOT NULL,
    topic_id INTEGER,
    core_practical_id INTEGER,
    paper INTEGER,
    year INTEGER,
    page_count INTEGER NOT NULL DEFAULT 0,
    indexed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS kb_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES kb_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    page_number INTEGER NOT NULL,
    content TEXT NOT NULL,
    vector_json TEXT NOT NULL DEFAULT '{}',
    metadata_json TEXT NOT NULL DEFAULT '{}'
);

CREATE VIRTUAL TABLE IF NOT EXISTS kb_chunks_fts USING fts5(
    content,
    file_name,
    source_corpus,
    doc_type
);
"""


def get_connection(db_path: Path) -> sqlite3.Connection:
    """Open a configured SQLite connection with Row factory enabled."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path) -> None:
    """Create tables and idempotently seed all 13 Topics, PMT sub-topics, and 16 Core Practicals."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        seed_syllabus(conn)
        conn.commit()
    finally:
        conn.close()


def seed_syllabus(conn: sqlite3.Connection) -> None:
    """Idempotently populate topics, subtopics, core_practicals, and baseline mastery records."""
    for topic in TOPICS:
        conn.execute(
            """
            INSERT INTO topics (id, name, papers_json, spec_range, pmt_url, suggested_sim)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                papers_json = excluded.papers_json,
                spec_range = excluded.spec_range,
                pmt_url = excluded.pmt_url,
                suggested_sim = excluded.suggested_sim
            """,
            (
                topic.id,
                topic.name,
                json.dumps(list(topic.papers)),
                topic.spec_range,
                topic.pmt_url,
                topic.suggested_sim,
            ),
        )
        conn.execute(
            "INSERT OR IGNORE INTO mastery_records (entity_type, entity_id) VALUES ('topic', ?)",
            (str(topic.id),),
        )
        for st in topic.subtopics:
            conn.execute(
                """
                INSERT INTO subtopics (id, topic_id, name, pmt_question_packs_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    topic_id = excluded.topic_id,
                    name = excluded.name,
                    pmt_question_packs_json = excluded.pmt_question_packs_json
                """,
                (
                    st.id,
                    st.topic_id,
                    st.name,
                    json.dumps(list(st.pmt_question_packs)),
                ),
            )
            conn.execute(
                "INSERT OR IGNORE INTO mastery_records (entity_type, entity_id) VALUES ('subtopic', ?)",
                (st.id,),
            )

    for cp in CORE_PRACTICALS:
        conn.execute(
            """
            INSERT INTO core_practicals (id, code, title, topic_id, pmt_url)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                code = excluded.code,
                title = excluded.title,
                topic_id = excluded.topic_id,
                pmt_url = excluded.pmt_url
            """,
            (cp.id, cp.code, cp.title, cp.topic_id, cp.pmt_url),
        )
        conn.execute(
            "INSERT OR IGNORE INTO mastery_records (entity_type, entity_id) VALUES ('core_practical', ?)",
            (f"CP{cp.id:02d}",),
        )
