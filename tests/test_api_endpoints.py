"""End-to-end FastAPI TestClient integration tests covering all REST, SSE, and frontend endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from agent.llm.providers import OfflineRuleProvider
from backend.main import create_app
from tests.conftest import write_minimal_pdf


def test_full_api_lifecycle(temp_settings):
    app = create_app(settings=temp_settings, llm_provider=OfflineRuleProvider())
    with TestClient(app) as client:
        # 1. Frontend & health
        idx = client.get("/")
        assert idx.status_code == 200
        assert "Edexcel A-Level Physics Agent" in idx.text

        health = client.get("/api/health").json()
        assert health["status"] == "ok"
        assert health["db_ready"] is True

        # 2. Curriculum (13 topics + 16 CPs + 14 constants)
        curr = client.get("/api/curriculum").json()
        assert len(curr["topics"]) == 13
        assert len(curr["core_practicals"]) == 16
        assert len(curr["constants"]) == 14

        p1 = client.get("/api/curriculum?paper=1").json()
        assert [t["id"] for t in p1["topics"]] == [1, 2, 3, 6, 7, 8]

        # 3. Create Socratic session & send Turn 1 (must not leak)
        sess = client.post("/api/sessions", json={"mode": "socratic", "topic_id": 2}).json()
        turn1 = client.post(
            "/api/chat",
            json={
                "session_id": sess["session_id"],
                "message": "A 2 kg ball is dropped from 5.0 m. Calculate impact velocity.",
            },
        ).json()
        assert turn1["socratic_state"] == "STEP_2_MODELING"
        assert "?" in turn1["reply"]

        # 4. SSE stream endpoint works
        stream_resp = client.post(
            "/api/chat/stream",
            json={"session_id": sess["session_id"], "message": "GPE converts to KE."},
        )
        assert stream_resp.status_code == 200
        assert "event: done" in stream_resp.text

        # 5. Strict Examiner catches missing unit and logs into Mastery Tracker
        grade = client.post(
            "/api/examiner/grade",
            json={
                "question": "Calculate the kinetic energy of a 2.0 kg trolley moving at 4.0 m s^-1.",
                "student_answer": "Ek = 0.5 * 2.0 * 4.0^2 = 16",
                "marks_total": 2,
                "command_word": "Calculate",
                "topic_id": 2,
            },
        ).json()
        assert any(f["code"] == "missing_unit" for f in grade["deterministic_flags"])
        assert grade["marks_awarded"] <= 1

        # 6. Practicals drill, uncertainty & graph tools
        drill = client.post("/api/practicals/drill", json={"core_practical_id": 8, "drill_type": "graph"}).json()
        assert drill["code"] == "CP 08"

        unc = client.post(
            "/api/practicals/uncertainty",
            json={
                "operation": "divide",
                "measurements": [
                    {"name": "V", "value": 6.0, "resolution": 0.2, "unit": "V"},
                    {"name": "I", "value": 0.25, "resolution": 0.02, "unit": "A"},
                ],
            },
        ).json()
        assert unc["value"] == 24.0
        assert unc["dominant_source"] == "I"

        graph = client.post(
            "/api/practicals/graph-analyze",
            json={"points": [{"x": 1, "y": 2, "y_err": 0.1}, {"x": 3, "y": 6, "y_err": 0.1}]},
        ).json()
        assert round(graph["best_gradient"], 4) == 2.0

        # 7. KB drop-in ingest & dual-corpus search
        pdf_e = write_minimal_pdf(
            temp_settings.edexcel_dir / "9PH0_01_Spec_Capacitors.pdf",
            ["Edexcel 9PH0 Topic 7 Capacitance time constant RC = resistance times capacitance."],
        )
        pdf_p = write_minimal_pdf(
            temp_settings.pmt_dir / "PMT_Topic7_Capacitors_Notes.pdf",
            ["PMT Detailed Notes Topic 7 Capacitors exponential discharge V = V0 exp(-t/RC)."],
        )
        assert pdf_e.exists() and pdf_p.exists()

        ingest = client.post("/api/kb/ingest", json={"force_reindex": False}).json()
        assert ingest["edexcel_documents"] == 1
        assert ingest["pmt_documents"] == 1

        search = client.get("/api/kb/search?q=capacitor+time+constant+RC&corpus=all").json()
        assert {"edexcel", "pmt"}.issubset({r["source_corpus"] for r in search["results"]})

        # 8. Mastery endpoint reflects graded attempt
        mastery = client.get("/api/mastery").json()
        assert mastery["pitfall_summary"].get("missing_unit", 0) >= 1
