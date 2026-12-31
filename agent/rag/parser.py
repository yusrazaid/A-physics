"""Local PDF/text extractor and Edexcel 9PH0 / PMT metadata classifier."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from agent.domain.core_practicals import infer_core_practical_from_text
from agent.domain.syllabus import infer_topic_from_text

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


@dataclass(frozen=True)
class ParsedPage:
    page_number: int
    text: str


@dataclass(frozen=True)
class ParsedDocument:
    file_path: str
    file_name: str
    sha256: str
    source_corpus: str  # "edexcel" | "pmt"
    doc_type: str
    topic_id: int | None
    core_practical_id: int | None
    paper: int | None
    year: int | None
    pages: list[ParsedPage]


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            hasher.update(block)
    return hasher.hexdigest()


def _classify_doc_type(source_corpus: str, filename: str, first_page_text: str) -> str:
    probe = f"{filename}\n{first_page_text[:1500]}".lower()
    if source_corpus == "pmt":
        if "definition" in probe:
            return "pmt_definitions"
        if "key point" in probe or "key-point" in probe:
            return "pmt_key_points"
        if "cp 0" in probe or "cp 1" in probe or "core practical" in probe or "practical" in filename.lower():
            return "pmt_practical_notes"
        if re.search(r"\bms\b|mark\s*scheme", probe):
            return "pmt_topic_ms"
        if re.search(r"\bqp\b|question\s*paper|questions\s*by\s*topic", probe):
            return "pmt_topic_qp"
        return "pmt_detailed_notes"

    # source_corpus == "edexcel"
    if "formula" in probe or "list of data" in probe:
        return "formula_booklet"
    if "examiner" in probe and "report" in probe or "_er" in filename.lower() or "pef" in filename.lower():
        return "examiner_report"
    if "mark scheme" in probe or re.search(r"(?:_|-)ms\b|rms", filename.lower()):
        return "mark_scheme"
    if "specification" in probe or "spec" in filename.lower():
        return "specification"
    if "core practical" in probe and "guide" in probe:
        return "practical_guide"
    return "past_paper"


def _infer_paper(filename: str, first_page_text: str) -> int | None:
    probe = f"{filename} {first_page_text[:1000]}"
    m = re.search(r"9ph0[/_ -]?0?([123])\b|paper[\s_-]*0?([123])\b", probe, re.IGNORECASE)
    if m:
        return int(m.group(1) or m.group(2))
    return None


def _infer_year(filename: str, first_page_text: str) -> int | None:
    probe = f"{filename} {first_page_text[:600]}"
    m = re.search(r"\b(201[5-9]|202[0-9])\b", probe)
    return int(m.group(1)) if m else None


def parse_local_file(path: Path, source_corpus: str) -> ParsedDocument:
    """Extract text page-by-page from a local PDF/MD/TXT file and infer 9PH0/PMT metadata."""
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported knowledge base file extension: {ext}")

    pages: list[ParsedPage] = []
    if ext == ".pdf":
        reader = PdfReader(str(path))
        for idx, page in enumerate(reader.pages, start=1):
            raw = page.extract_text() or ""
            cleaned = re.sub(r"[ \t]+", " ", raw)
            cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
            if cleaned:
                pages.append(ParsedPage(page_number=idx, text=cleaned))
    else:
        content = path.read_text(encoding="utf-8", errors="replace").strip()
        if content:
            pages.append(ParsedPage(page_number=1, text=content))

    first_text = pages[0].text if pages else ""
    combined_probe = f"{path.name}\n{first_text[:2500]}"
    doc_type = _classify_doc_type(source_corpus, path.name, first_text)
    topic_id, _ = infer_topic_from_text(combined_probe)
    cp_id = infer_core_practical_from_text(combined_probe)
    paper = _infer_paper(path.name, first_text)
    year = _infer_year(path.name, first_text)

    return ParsedDocument(
        file_path=str(path.resolve()),
        file_name=path.name,
        sha256=compute_sha256(path),
        source_corpus=source_corpus,
        doc_type=doc_type,
        topic_id=topic_id,
        core_practical_id=cp_id,
        paper=paper,
        year=year,
        pages=pages,
    )
