"""Shared pytest fixtures: temp SQLite DB, synthetic PDF builder, and isolated FastAPI settings."""

from __future__ import annotations

from pathlib import Path

import pytest

from agent.config import Settings
from backend.db import get_connection, init_db


def write_minimal_pdf(path: Path, pages_text: list[str]) -> Path:
    """Write a valid multi-page PDF 1.4 file readable by pypdf without external dependencies."""
    path.parent.mkdir(parents=True, exist_ok=True)
    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    # 1: Catalog, 2: Pages (placeholders updated below), 3: Font
    add_obj(b"")  # id 1
    add_obj(b"")  # id 2
    font_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    page_ids: list[int] = []
    for text in pages_text:
        safe_lines = [
            line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            for line in text.splitlines()
            if line.strip()
        ]
        stream_parts = [b"BT /F1 11 Tf 40 760 Td 14 TL"]
        for idx, line in enumerate(safe_lines):
            encoded = line.encode("latin-1", errors="replace")
            if idx == 0:
                stream_parts.append(b"(" + encoded + b") Tj")
            else:
                stream_parts.append(b"T* (" + encoded + b") Tj")
        stream_parts.append(b"ET")
        stream_bytes = b"\n".join(stream_parts)
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        page_id = add_obj(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>".encode(
                "ascii"
            )
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")

    # Assemble PDF with accurate xref byte offsets
    chunks: list[bytes] = [b"%PDF-1.4\n"]
    offsets: list[int] = [0]
    for obj_num, body in enumerate(objects, start=1):
        offsets.append(sum(len(c) for c in chunks))
        chunks.append(f"{obj_num} 0 obj\n".encode("ascii") + body + b"\nendobj\n")

    xref_pos = sum(len(c) for c in chunks)
    xref_lines = [f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii")]
    for off in offsets[1:]:
        xref_lines.append(f"{off:010d} 00000 n \n".encode("ascii"))
    trailer = (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode("ascii")

    path.write_bytes(b"".join(chunks + xref_lines + [trailer]))
    return path


@pytest.fixture()
def temp_settings(tmp_path: Path) -> Settings:
    edexcel_dir = tmp_path / "knowledge_base" / "edexcel"
    pmt_dir = tmp_path / "knowledge_base" / "pmt"
    edexcel_dir.mkdir(parents=True, exist_ok=True)
    pmt_dir.mkdir(parents=True, exist_ok=True)
    db_file = tmp_path / "data" / "test_aphysics.db"
    return Settings(
        LLM_PROVIDER="offline",
        LLM_MODEL="test-offline",
        DATABASE_PATH=str(db_file),
        KB_EDEXCEL_DIR=str(edexcel_dir),
        KB_PMT_DIR=str(pmt_dir),
    )


@pytest.fixture()
def db_conn(temp_settings: Settings):
    init_db(temp_settings.db_file)
    conn = get_connection(temp_settings.db_file)
    try:
        yield conn
    finally:
        conn.close()
