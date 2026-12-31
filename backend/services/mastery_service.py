"""PMT-aligned Syllabus Mastery Tracker & Examiner Pitfall analytics service."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from typing import Any

from agent.domain.core_practicals import CORE_PRACTICALS_BY_ID
from agent.domain.syllabus import PAPER_METADATA, PMT_PRACTICALS_URL, SUBTOPICS_BY_ID, TOPICS_BY_ID

EWMA_ALPHA = 0.35


def classify_mastery_status(score: float, attempts: int) -> str:
    if attempts <= 0:
        return "not_started"
    if score >= 80.0 and attempts >= 2:
        return "exam_ready"
    if score >= 55.0:
        return "proficient"
    return "developing"


def update_entity_mastery(
    conn: sqlite3.Connection,
    *,
    entity_type: str,
    entity_id: str,
    marks_awarded: int,
    marks_total: int,
    assist_factor: float = 1.0,
) -> dict[str, Any]:
    """Update a single topic/subtopic/core_practical mastery record using EWMA."""
    row = conn.execute(
        "SELECT * FROM mastery_records WHERE entity_type = ? AND entity_id = ?",
        (entity_type, entity_id),
    ).fetchone()
    now_iso = datetime.now(UTC).isoformat()
    safe_total = max(1, marks_total)
    attempt_score = max(0.0, min(100.0, (marks_awarded / safe_total) * 100.0 * assist_factor))

    if row is None:
        new_score = round(attempt_score, 1)
        attempts = 1
        earned = marks_awarded
        possible = safe_total
    else:
        attempts = int(row["attempts_count"]) + 1
        old_score = float(row["mastery_score"])
        if attempts == 1:
            new_score = round(attempt_score, 1)
        else:
            new_score = round((1.0 - EWMA_ALPHA) * old_score + EWMA_ALPHA * attempt_score, 1)
        earned = int(row["marks_earned_total"]) + marks_awarded
        possible = int(row["marks_possible_total"]) + safe_total

    status = classify_mastery_status(new_score, attempts)
    conn.execute(
        """
        INSERT INTO mastery_records (
            entity_type, entity_id, mastery_score, status,
            attempts_count, marks_earned_total, marks_possible_total, last_practised_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(entity_type, entity_id) DO UPDATE SET
            mastery_score = excluded.mastery_score,
            status = excluded.status,
            attempts_count = excluded.attempts_count,
            marks_earned_total = excluded.marks_earned_total,
            marks_possible_total = excluded.marks_possible_total,
            last_practised_at = excluded.last_practised_at
        """,
        (entity_type, entity_id, new_score, status, attempts, earned, possible, now_iso),
    )
    return {
        "entity_type": entity_type,
        "entity_id": entity_id,
        "mastery_score": new_score,
        "status": status,
        "attempts_count": attempts,
    }


def record_examiner_attempt(
    conn: sqlite3.Connection,
    *,
    session_id: str | None,
    topic_id: int | None,
    subtopic_id: str | None,
    core_practical_id: int | None,
    command_word: str,
    marks_awarded: int,
    marks_total: int,
    is_six_marker: bool,
    verdict_dict: dict[str, Any],
    pitfall_tags: list[str],
    flag_details: list[tuple[str, str]],
) -> int:
    """Persist graded Examiner attempt, pitfall logs, and update topic/subtopic/CP mastery."""
    now_iso = datetime.now(UTC).isoformat()
    cur = conn.execute(
        """
        INSERT INTO examiner_attempts (
            session_id, topic_id, subtopic_id, core_practical_id,
            command_word, marks_awarded, marks_total, is_six_marker, verdict_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            session_id,
            topic_id,
            subtopic_id,
            core_practical_id,
            command_word,
            marks_awarded,
            marks_total,
            1 if is_six_marker else 0,
            json.dumps(verdict_dict),
            now_iso,
        ),
    )
    attempt_id = int(cur.lastrowid or 0)

    # Log detailed pitfalls
    logged_categories: set[str] = set()
    for category, detail in flag_details:
        conn.execute(
            "INSERT INTO pitfall_logs (attempt_id, topic_id, category, detail, created_at) VALUES (?, ?, ?, ?, ?)",
            (attempt_id, topic_id, category, detail, now_iso),
        )
        logged_categories.add(category)

    for tag in pitfall_tags:
        if tag not in logged_categories:
            conn.execute(
                "INSERT INTO pitfall_logs (attempt_id, topic_id, category, detail, created_at) VALUES (?, ?, ?, ?, ?)",
                (attempt_id, topic_id, tag, f"Flagged during {command_word} grading", now_iso),
            )

    if subtopic_id and subtopic_id in SUBTOPICS_BY_ID:
        update_entity_mastery(
            conn,
            entity_type="subtopic",
            entity_id=subtopic_id,
            marks_awarded=marks_awarded,
            marks_total=marks_total,
            assist_factor=1.0,
        )
    if topic_id and topic_id in TOPICS_BY_ID:
        update_entity_mastery(
            conn,
            entity_type="topic",
            entity_id=str(topic_id),
            marks_awarded=marks_awarded,
            marks_total=marks_total,
            assist_factor=1.0,
        )
    if core_practical_id and core_practical_id in CORE_PRACTICALS_BY_ID:
        update_entity_mastery(
            conn,
            entity_type="core_practical",
            entity_id=f"CP{core_practical_id:02d}",
            marks_awarded=marks_awarded,
            marks_total=marks_total,
            assist_factor=1.0,
        )

    conn.commit()
    return attempt_id


def manual_override_mastery(
    conn: sqlite3.Connection,
    *,
    entity_type: str,
    entity_id: str,
    mastery_score: float | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    """Allow student to self-rate confidence on any topic, subtopic, or Core Practical."""
    row = conn.execute(
        "SELECT * FROM mastery_records WHERE entity_type = ? AND entity_id = ?",
        (entity_type, entity_id),
    ).fetchone()
    if row is None:
        raise KeyError(f"Unknown mastery entity {entity_type}/{entity_id}")

    score = float(row["mastery_score"]) if mastery_score is None else round(float(mastery_score), 1)
    attempts = int(row["attempts_count"])
    if status is None:
        if mastery_score is not None:
            new_status = classify_mastery_status(score, max(attempts, 2 if score >= 80 else 1))
        else:
            new_status = str(row["status"])
    else:
        new_status = status
        if mastery_score is None:
            status_defaults = {
                "not_started": 0.0,
                "developing": 35.0,
                "proficient": 68.0,
                "exam_ready": 88.0,
            }
            score = status_defaults[status]

    now_iso = datetime.now(UTC).isoformat()
    conn.execute(
        """
        UPDATE mastery_records
        SET mastery_score = ?, status = ?, last_practised_at = ?
        WHERE entity_type = ? AND entity_id = ?
        """,
        (score, new_status, now_iso, entity_type, entity_id),
    )
    conn.commit()
    return {
        "entity_type": entity_type,
        "entity_id": entity_id,
        "mastery_score": score,
        "status": new_status,
        "attempts_count": attempts,
        "last_practised_at": now_iso,
    }


def get_mastery_dashboard(conn: sqlite3.Connection) -> dict[str, Any]:
    """Build complete PMT-aligned mastery overview, paper readiness, pitfalls, and priority queue."""
    mastery_rows = conn.execute("SELECT * FROM mastery_records").fetchall()
    mastery_map: dict[tuple[str, str], dict[str, Any]] = {
        (str(r["entity_type"]), str(r["entity_id"])): dict(r) for r in mastery_rows
    }

    pitfall_rows = conn.execute(
        """
        SELECT category, COUNT(*) AS count
        FROM pitfall_logs
        GROUP BY category
        ORDER BY count DESC
        """
    ).fetchall()
    pitfall_summary = {str(r["category"]): int(r["count"]) for r in pitfall_rows}

    topic_pitfalls_rows = conn.execute(
        """
        SELECT topic_id, category, COUNT(*) AS count
        FROM pitfall_logs
        WHERE topic_id IS NOT NULL
        GROUP BY topic_id, category
        ORDER BY count DESC
        """
    ).fetchall()
    topic_top_pitfall: dict[int, str] = {}
    for r in topic_pitfalls_rows:
        tid = int(r["topic_id"])
        if tid not in topic_top_pitfall:
            topic_top_pitfall[tid] = f"{r['category']} ({r['count']}x)"

    topics_out: list[dict[str, Any]] = []
    priority_candidates: list[dict[str, Any]] = []

    for topic_id in sorted(TOPICS_BY_ID.keys()):
        t = TOPICS_BY_ID[topic_id]
        t_rec = mastery_map.get(("topic", str(topic_id)), {})
        subtopics_out: list[dict[str, Any]] = []
        sub_scores: list[float] = []

        for st in t.subtopics:
            st_rec = mastery_map.get(("subtopic", st.id), {})
            st_score = float(st_rec.get("mastery_score", 0.0))
            st_attempts = int(st_rec.get("attempts_count", 0))
            st_status = str(st_rec.get("status", "not_started"))
            sub_scores.append(st_score)
            subtopics_out.append(
                {
                    "id": st.id,
                    "name": st.name,
                    "pmt_question_packs": list(st.pmt_question_packs),
                    "pmt_url": t.pmt_url,
                    "mastery_score": st_score,
                    "status": st_status,
                    "attempts_count": st_attempts,
                    "last_practised_at": st_rec.get("last_practised_at"),
                }
            )
            if st_attempts > 0 and st_score < 75.0:
                priority_candidates.append(
                    {
                        "entity_type": "subtopic",
                        "entity_id": st.id,
                        "title": f"Topic {t.id} — {st.name}",
                        "topic_id": t.id,
                        "mastery_score": st_score,
                        "status": st_status,
                        "priority_weight": round((100.0 - st_score) * (1.2 if 3 in t.papers else 1.0), 1),
                        "top_pitfall": topic_top_pitfall.get(t.id),
                        "pmt_url": t.pmt_url,
                        "recommended_action": "Review PMT Summary Notes & Definitions, then drill in Strict Examiner mode.",
                    }
                )

        # Combine direct topic score with subtopic averages if topic hasn't been attempted directly
        t_score = float(t_rec.get("mastery_score", 0.0))
        t_attempts = int(t_rec.get("attempts_count", 0))
        if t_attempts == 0 and any(s > 0 for s in sub_scores):
            t_score = round(sum(sub_scores) / len(sub_scores), 1)
        t_status = str(t_rec.get("status", "not_started"))

        topics_out.append(
            {
                "id": t.id,
                "name": t.name,
                "papers": list(t.papers),
                "spec_range": t.spec_range,
                "pmt_url": t.pmt_url,
                "pmt_notes": list(t.pmt_notes),
                "core_practicals": list(t.core_practicals),
                "suggested_sim": t.suggested_sim,
                "mastery_score": t_score,
                "status": t_status,
                "attempts_count": t_attempts,
                "marks_earned_total": int(t_rec.get("marks_earned_total", 0)),
                "marks_possible_total": int(t_rec.get("marks_possible_total", 0)),
                "top_pitfall": topic_top_pitfall.get(t.id),
                "subtopics": subtopics_out,
            }
        )

    cps_out: list[dict[str, Any]] = []
    for cp_id in sorted(CORE_PRACTICALS_BY_ID.keys()):
        cp = CORE_PRACTICALS_BY_ID[cp_id]
        key = f"CP{cp.id:02d}"
        cp_rec = mastery_map.get(("core_practical", key), {})
        cp_score = float(cp_rec.get("mastery_score", 0.0))
        cp_attempts = int(cp_rec.get("attempts_count", 0))
        cp_status = str(cp_rec.get("status", "not_started"))
        cps_out.append(
            {
                "id": cp.id,
                "code": cp.code,
                "entity_id": key,
                "title": cp.title,
                "topic_id": cp.topic_id,
                "pmt_url": cp.pmt_url,
                "mastery_score": cp_score,
                "status": cp_status,
                "attempts_count": cp_attempts,
                "last_practised_at": cp_rec.get("last_practised_at"),
            }
        )
        if cp_attempts > 0 and cp_score < 75.0:
            priority_candidates.append(
                {
                    "entity_type": "core_practical",
                    "entity_id": key,
                    "title": f"{cp.code}: {cp.title}",
                    "topic_id": cp.topic_id,
                    "core_practical_id": cp.id,
                    "mastery_score": cp_score,
                    "status": cp_status,
                    "priority_weight": round((100.0 - cp_score) * 1.35, 1),
                    "top_pitfall": "Paper 3 practical / uncertainty skill",
                    "pmt_url": PMT_PRACTICALS_URL,
                    "recommended_action": "Run Paper 3 Lab Coach uncertainty & graph drill.",
                }
            )

    # If no attempts yet, populate starter priority queue with high-leverage Year 12/13 essentials
    if not priority_candidates:
        starter_topics = [1, 2, 3, 5, 7]
        for tid in starter_topics:
            t = TOPICS_BY_ID[tid]
            priority_candidates.append(
                {
                    "entity_type": "topic",
                    "entity_id": str(t.id),
                    "title": f"Topic {t.id}: {t.name}",
                    "topic_id": t.id,
                    "mastery_score": 0.0,
                    "status": "not_started",
                    "priority_weight": 100.0 - tid,
                    "top_pitfall": None,
                    "pmt_url": t.pmt_url,
                    "recommended_action": "Start with PMT Definitions & Key Points, then practise in Socratic Tutor mode.",
                }
            )

    priority_candidates.sort(key=lambda item: item["priority_weight"], reverse=True)

    # Compute per-paper and overall mastery averages
    topic_score_by_id = {t["id"]: float(t["mastery_score"]) for t in topics_out}
    cp_avg = sum(float(c["mastery_score"]) for c in cps_out) / len(cps_out)
    papers_out: dict[str, dict[str, Any]] = {}
    for p_num, p_meta in PAPER_METADATA.items():
        raw_topics = p_meta["topics"]
        t_ids = [int(x) for x in raw_topics] if isinstance(raw_topics, list) else []
        t_avg = sum(topic_score_by_id[tid] for tid in t_ids) / max(1, len(t_ids))
        # Paper 3 blends all 13 topics (60%) + 16 Core Practicals (40%)
        paper_pct = round(0.6 * t_avg + 0.4 * cp_avg, 1) if p_num == 3 else round(t_avg, 1)
        papers_out[str(p_num)] = {
            "paper": p_num,
            "code": p_meta["code"],
            "title": p_meta["title"],
            "weight_pct": p_meta["weight_pct"],
            "mastery_pct": paper_pct,
        }

    overall_pct = round(
        0.30 * papers_out["1"]["mastery_pct"]
        + 0.30 * papers_out["2"]["mastery_pct"]
        + 0.40 * papers_out["3"]["mastery_pct"],
        1,
    )

    recent_attempts = [
        dict(r)
        for r in conn.execute(
            """
            SELECT id, topic_id, subtopic_id, core_practical_id, command_word,
                   marks_awarded, marks_total, is_six_marker, created_at
            FROM examiner_attempts
            ORDER BY id DESC
            LIMIT 10
            """
        ).fetchall()
    ]

    return {
        "overall_pct": overall_pct,
        "papers": papers_out,
        "topics": topics_out,
        "core_practicals": cps_out,
        "priority_queue": priority_candidates[:6],
        "pitfall_summary": pitfall_summary,
        "recent_attempts": recent_attempts,
    }
