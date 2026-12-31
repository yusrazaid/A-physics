"""Structure-aware text chunker and lightweight local TF vectoriser."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from agent.rag.parser import ParsedPage

_STOPWORDS = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "can", "will", "would", "should", "could",
    "into", "onto", "upon", "about", "which", "when", "where", "what", "why", "how",
    "your", "their", "they", "them", "there", "then", "than", "also", "been", "being",
    "each", "such", "more", "most", "some", "only", "very", "used", "using", "page",
}

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9\-\+\^\._/]{1,}")


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    page_number: int
    content: str
    tf_vector: dict[str, float]


def tokenize(text: str) -> list[str]:
    """Tokenize physics text preserving terms like 9ph0/03, m/s^2, cp08, emf."""
    tokens = _TOKEN_RE.findall(text.lower())
    return [t.strip("._/") for t in tokens if len(t) >= 2 and t not in _STOPWORDS]


def build_tf_vector(text: str, max_terms: int = 80) -> dict[str, float]:
    """Build an L2-normalised sublinear term-frequency vector for fast offline cosine scoring."""
    tokens = tokenize(text)
    if not tokens:
        return {}
    counts = Counter(tokens).most_common(max_terms)
    weights = {term: 1.0 + math.log(count) for term, count in counts}
    norm = math.sqrt(sum(v * v for v in weights.values()))
    if norm == 0:
        return {}
    return {term: round(val / norm, 4) for term, val in weights.items()}


def cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    return sum(val * vec_b[term] for term, val in vec_a.items() if term in vec_b)


def chunk_pages(
    pages: list[ParsedPage],
    *,
    max_chars: int = 1600,
    overlap_chars: int = 200,
) -> list[TextChunk]:
    """Split extracted document pages into overlapping, paragraph-respecting chunks."""
    chunks: list[TextChunk] = []
    chunk_idx = 0

    for page in pages:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", page.text) if p.strip()]
        if not paragraphs:
            continue

        buffer = ""
        for para in paragraphs:
            if len(para) > max_chars:
                # Flush current buffer first
                if buffer:
                    chunks.append(
                        TextChunk(
                            chunk_index=chunk_idx,
                            page_number=page.page_number,
                            content=buffer.strip(),
                            tf_vector=build_tf_vector(buffer),
                        )
                    )
                    chunk_idx += 1
                    buffer = ""
                # Slice oversized paragraph on sentence/word boundaries
                start = 0
                while start < len(para):
                    end = min(len(para), start + max_chars)
                    if end < len(para):
                        space_pos = para.rfind(" ", start + max_chars // 2, end)
                        if space_pos != -1:
                            end = space_pos
                    piece = para[start:end].strip()
                    if piece:
                        chunks.append(
                            TextChunk(
                                chunk_index=chunk_idx,
                                page_number=page.page_number,
                                content=piece,
                                tf_vector=build_tf_vector(piece),
                            )
                        )
                        chunk_idx += 1
                    if end >= len(para):
                        break
                    start = max(end - overlap_chars, start + 1)
                continue

            candidate = f"{buffer}\n\n{para}" if buffer else para
            if len(candidate) <= max_chars:
                buffer = candidate
            else:
                chunks.append(
                    TextChunk(
                        chunk_index=chunk_idx,
                        page_number=page.page_number,
                        content=buffer.strip(),
                        tf_vector=build_tf_vector(buffer),
                    )
                )
                chunk_idx += 1
                tail = buffer[-overlap_chars:].strip() if overlap_chars > 0 else ""
                buffer = f"{tail}\n\n{para}".strip() if tail else para

        if buffer.strip():
            chunks.append(
                TextChunk(
                    chunk_index=chunk_idx,
                    page_number=page.page_number,
                    content=buffer.strip(),
                    tf_vector=build_tf_vector(buffer),
                )
            )
            chunk_idx += 1

    return chunks
