"""Automated tests verifying PMT-aligned SQLite Mastery Tracker across 13 topics and 16 Core Practicals."""

from __future__ import annotations

from backend.services.mastery_service import (
    get_mastery_dashboard,
    manual_override_mastery,
    record_examiner_attempt,
)


def test_mastery_tracker_seeds_13_topics_16_cps_and_tracks_weak_areas(db_conn):
    initial = get_mastery_dashboard(db_conn)
    assert len(initial["topics"]) == 13
    assert len(initial["core_practicals"]) == 16
    assert initial["overall_pct"] == 0.0
    # Verify exact PMT URLs are seeded
    t3 = next(t for t in initial["topics"] if t["id"] == 3)
    assert t3["pmt_url"] == "https://www.physicsandmathstutor.com/physics-revision/a-level-edexcel/electric-circuits/"
    assert len(t3["subtopics"]) == 2

    # Record a weak Examiner attempt in Topic 3 (3.1 Electric Circuits) + CP 03
    record_examiner_attempt(
        db_conn,
        session_id=None,
        topic_id=3,
        subtopic_id="3.1",
        core_practical_id=3,
        command_word="Calculate",
        marks_awarded=1,
        marks_total=4,
        is_six_marker=False,
        verdict_dict={"marks_awarded": 1, "marks_total": 4},
        pitfall_tags=["missing_unit", "sig_fig"],
        flag_details=[("missing_unit", "Omitted V unit")],
    )

    updated = get_mastery_dashboard(db_conn)
    assert updated["pitfall_summary"]["missing_unit"] == 1
    assert updated["pitfall_summary"]["sig_fig"] == 1
    assert updated["overall_pct"] > 0.0
    # Weak subtopic 3.1 & CP03 must surface in Priority Revision Queue with direct PMT URLs
    pq_ids = {(item["entity_type"], item["entity_id"]) for item in updated["priority_queue"]}
    assert ("subtopic", "3.1") in pq_ids
    assert ("core_practical", "CP03") in pq_ids
    pq_31 = next(i for i in updated["priority_queue"] if i["entity_id"] == "3.1")
    assert pq_31["pmt_url"] == t3["pmt_url"]

    # Manual confidence override updates status and score cleanly
    overridden = manual_override_mastery(
        db_conn,
        entity_type="core_practical",
        entity_id="CP08",
        status="exam_ready",
    )
    assert overridden["status"] == "exam_ready"
    assert overridden["mastery_score"] >= 80.0
