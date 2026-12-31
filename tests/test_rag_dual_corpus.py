"""Automated tests verifying dual-corpus local PDF RAG ingestion & retrieval from edexcel/ and pmt/."""

from __future__ import annotations

from agent.rag.indexer import ingest_knowledge_base
from agent.rag.retriever import retrieve_context
from tests.conftest import write_minimal_pdf


def test_rag_ingests_and_retrieves_from_both_edexcel_and_pmt_pdfs(temp_settings, db_conn):
    # Create realistic synthetic PDFs in BOTH /knowledge_base/edexcel/ and /knowledge_base/pmt/
    write_minimal_pdf(
        temp_settings.edexcel_dir / "9PH0_02_2024_MS_Photoelectric.pdf",
        [
            "Pearson Edexcel Level 3 Advanced GCE in Physics 9PH0/02 Mark Scheme June 2024\n"
            "Question 12 Photoelectric effect and threshold frequency.\n"
            "MP1: Threshold frequency is the minimum frequency of incident radiation required to release photoelectrons from a metal surface.\n"
            "MP2: Under wave theory energy builds up continuously so electrons would be emitted at any frequency.\n"
            "MP3: A photon is a discrete quantum of electromagnetic energy E = hf.",
        ],
    )
    write_minimal_pdf(
        temp_settings.edexcel_dir / "9PH0_03_2024_ER_CP08.pdf",
        [
            "Examiners Report June 2024 GCE Physics 9PH0/03\n"
            "Core Practical 8 diffraction grating wavelength of light from a laser.\n"
            "Candidates frequently confused N lines per metre with grating spacing d = 1/N in n lambda = d sin theta.",
        ],
    )
    write_minimal_pdf(
        temp_settings.pmt_dir / "PMT_Topic5_Waves_Definitions.pdf",
        [
            "Physics and Maths Tutor Edexcel A-Level Physics Topic 5 Definitions\n"
            "Threshold frequency: the minimum frequency of photons needed to emit electrons via the photoelectric effect.\n"
            "Work function phi: minimum energy required to liberate an electron from the surface of a metal.",
        ],
    )
    write_minimal_pdf(
        temp_settings.pmt_dir / "PMT_CP08_Diffraction_Grating_Notes.pdf",
        [
            "PMT Practical Skills Notes CP 08 Determine the Wavelength of Light using a Diffraction Grating.\n"
            "Measure distance 2x between left and right matching orders -n and +n on screen at large distance D to halve percentage uncertainty.",
        ],
    )

    # First ingest: all 4 PDFs indexed across both corpora
    summary1 = ingest_knowledge_base(db_conn, temp_settings.edexcel_dir, temp_settings.pmt_dir)
    assert summary1.added == 4
    assert summary1.failed == []
    assert summary1.edexcel_documents == 2
    assert summary1.pmt_documents == 2
    assert summary1.total_chunks >= 4

    # Second ingest: SHA-256 deduplication skips unchanged PDFs
    summary2 = ingest_knowledge_base(db_conn, temp_settings.edexcel_dir, temp_settings.pmt_dir)
    assert summary2.added == 0
    assert summary2.updated == 0
    assert summary2.skipped == 4

    # Dual-corpus retrieval for Topic 5 photoelectric question MUST return both edexcel and pmt chunks
    photo_hits = retrieve_context(
        db_conn,
        "threshold frequency photoelectric effect photon work function",
        top_k=4,
        corpus="all",
        topic_id=5,
        mode="examiner",
        include_seed_fallback=False,
    )
    corpora_seen = {h.source_corpus for h in photo_hits}
    assert "edexcel" in corpora_seen
    assert "pmt" in corpora_seen
    assert any("9PH0_02_2024_MS_Photoelectric.pdf" in h.file_name for h in photo_hits)
    assert any("PMT_Topic5_Waves_Definitions.pdf" in h.file_name for h in photo_hits)

    # Dual-corpus retrieval for CP 08 diffraction grating MUST tag CP 8 and pull from both folders
    cp8_hits = retrieve_context(
        db_conn,
        "CP 08 diffraction grating laser wavelength spacing",
        top_k=4,
        corpus="all",
        core_practical_id=8,
        mode="lab_coach",
        include_seed_fallback=False,
    )
    assert {"edexcel", "pmt"}.issubset({h.source_corpus for h in cp8_hits})
    assert all(h.core_practical_id == 8 for h in cp8_hits)
