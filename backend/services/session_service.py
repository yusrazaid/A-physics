"""Session & chat history persistence service."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from typing import Any

from agent.llm.base import ChatMessage


def create_session(
    conn: sqlite3.Connection,
    *,
    mode: str = "socratic",
    topic_id: int | None = None,
    subtopic_id: str | None = None,
    core_practical_id: int | None = None,
) -> dict[str, Any]:
    session_id = str(uuid.uuid4())
    now_iso = datetime.now(UTC).isoformat()
    conn.execute(
        """
        INSERT INTO sessions (
            id, mode, topic_id, subtopic_id, core_practical_id,
            socratic_state, socratic_turn_count, hint_level, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, 'STEP_1_INTUITION', 0, 0, ?, ?)
        """,
        (session_id, mode, topic_id, subtopic_id, core_practical_id, now_iso, now_iso),
    )
    conn.commit()
    return get_session(conn, session_id)  # type: ignore[return-value]


def get_session(conn: sqlite3.Connection, session_id: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if row is None:
        return None
    d = dict(row)
    d["session_id"] = d.pop("id")
    return d


def list_sessions(conn: sqlite3.Connection, limit: int = 20) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM sessions ORDER BY updated_at DESC LIMIT ?", (limit,)
    ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        d = dict(r)
        d["session_id"] = d.pop("id")
        out.append(d)
    return out


def get_session_messages(conn: sqlite3.Connection, session_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC",
        (session_id,),
    ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        out.append(
            {
                "id": int(r["id"]),
                "role": str(r["role"]),
                "content": str(r["content"]),
                "citations": json.loads(r["citations_json"] or "[]"),
                "metadata": json.loads(r["metadata_json"] or "{}"),
                "created_at": str(r["created_at"]),
            }
        )
    return out


def get_chat_history(conn: sqlite3.Connection, session_id: str, max_messages: int = 16) -> list[ChatMessage]:
    rows = conn.execute(
        """
        SELECT role, content FROM messages
        WHERE session_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (session_id, max_messages),
    ).fetchall()
    return [ChatMessage(role=str(r["role"]), content=str(r["content"])) for r in reversed(rows)]


def append_message(
    conn: sqlite3.Connection,
    *,
    session_id: str,
    role: str,
    content: str,
    citations: list[dict[str, Any]] | None = None,
    metadata: dict[str, Any] | None = None,
) -> int:
    now_iso = datetime.now(UTC).isoformat()
    cur = conn.execute(
        """
        INSERT INTO messages (session_id, role, content, citations_json, metadata_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            session_id,
            role,
            content,
            json.dumps(citations or []),
            json.dumps(metadata or {}),
            now_iso,
        ),
    )
    conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now_iso, session_id))
    conn.commit()
    return int(cur.lastrowid or 0)


def update_session_state(
    conn: sqlite3.Connection,
    *,
    session_id: str,
    socratic_state: str,
    turn_count: int,
    hint_level: int,
    topic_id: int | None = None,
    subtopic_id: str | None = None,
    core_practical_id: int | None = None,
) -> None:
    now_iso = datetime.now(UTC).isoformat()
    conn.execute(
        """
        UPDATE sessions
        SET socratic_state = ?,
            socratic_turn_count = ?,
            hint_level = ?,
            topic_id = COALESCE(?, topic_id),
            subtopic_id = COALESCE(?, subtopic_id),
            core_practical_id = COALESCE(?, core_practical_id),
            updated_at = ?
        WHERE id = ?
        """,
        (
            socratic_state,
            turn_count,
            hint_level,
            topic_id,
            subtopic_id,
            core_practical_id,
            now_iso,
            session_id,
        ),
    )
    conn.commit()
