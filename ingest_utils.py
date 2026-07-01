"""
ingest_utils.py — turn uploaded files (json / markdown / pdf) into plain text,
then split that text into chunks.

PDF has two modes:
- "parsed": extract text page by page using pypdf, clean whitespace, keep
            page boundaries in mind (nicer, more structured text).
- "raw":    just pull raw text out and chunk it by fixed size, no cleanup.
"""

import json
import re


# ---------------- File -> text ----------------

def json_to_text(file_bytes: bytes) -> str:
    """Pretty-print JSON into readable text (key: value lines) so it chunks well."""
    data = json.loads(file_bytes.decode("utf-8"))

    def flatten(obj, prefix=""):
        lines = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                new_prefix = f"{prefix}.{k}" if prefix else str(k)
                lines.extend(flatten(v, new_prefix))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                new_prefix = f"{prefix}[{i}]"
                lines.extend(flatten(v, new_prefix))
        else:
            lines.append(f"{prefix}: {obj}")
        return lines

    return "\n".join(flatten(data))


def markdown_to_text(file_bytes: bytes) -> str:
    """Markdown ni text-based hune hunale, hamile syntax noise chai halka clean garchau
    (e.g. '#', '*', '`') tara content jasko tesai rakhchau."""
    text = file_bytes.decode("utf-8")
    # keep it simple: strip markdown emphasis/heading markers but keep the words
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"[*_`>]", "", text)
    return text


def pdf_to_text_parsed(file_bytes: bytes) -> str:
    """Smart parse: extract per page with pypdf, clean whitespace."""
    from pypdf import PdfReader
    import io

    reader = PdfReader(io.BytesIO(file_bytes))
    pages_text = []
    for i, page in enumerate(reader.pages):
        raw = page.extract_text() or ""
        # collapse excess whitespace
        cleaned = re.sub(r"\s+", " ", raw).strip()
        if cleaned:
            pages_text.append(f"[Page {i + 1}]\n{cleaned}")
    return "\n\n".join(pages_text)


def pdf_to_text_raw(file_bytes: bytes) -> str:
    """Direct/raw mode: extract text with pypdf but no cleanup, just concatenate."""
    from pypdf import PdfReader
    import io

    reader = PdfReader(io.BytesIO(file_bytes))
    raw_parts = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(raw_parts)


# ---------------- Chunking ----------------

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """
    Simple sliding-window chunker over characters, snapped to sentence/word
    boundaries where possible. chunk_size / overlap are in characters.
    """
    text = text.strip()
    if not text:
        return []

    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")

    chunks = []
    start = 0
    n = len(text)

    while start < n:
        end = min(start + chunk_size, n)

        # try to snap end to the nearest sentence/paragraph boundary
        # (only if the boundary isn't too close to `start`, so we don't
        # produce tiny/degenerate chunks)
        if end < n:
            min_boundary_pos = start + int(chunk_size * 0.5)
            boundary = text.rfind("\n", min_boundary_pos, end)
            if boundary == -1:
                boundary = text.rfind(". ", min_boundary_pos, end)
            if boundary != -1:
                end = boundary + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= n:
            break
        start = end - overlap  # slide window with overlap

    return chunks
