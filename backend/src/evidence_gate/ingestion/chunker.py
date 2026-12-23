"""Section-aware Markdown document chunker with exact character citation offsets."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

_HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class DocumentChunkData:
    """Immutable chunk with exact source citation span offsets."""

    chunk_id: str
    doc_id: str
    source_file: str
    source_title: str
    section_heading: str
    text: str
    start_char: int
    end_char: int
    sha256: str


def chunk_markdown_document(
    content: str,
    *,
    doc_id: str,
    source_file: str,
    max_chunk_chars: int = 1200,
) -> list[DocumentChunkData]:
    """Split a Markdown document by headings and paragraphs while preserving exact char offsets."""
    lines_title_match = re.search(r"^#\s+(.+?)\s*$", content, flags=re.MULTILINE)
    source_title = lines_title_match.group(1).strip() if lines_title_match else doc_id

    matches = list(_HEADING_RE.finditer(content))
    sections: list[tuple[str, int, int]] = []
    if not matches:
        sections.append((source_title, 0, len(content)))
    else:
        for idx, m in enumerate(matches):
            level = len(m.group(1))
            if level == 1:
                continue
            heading = m.group(2).strip()
            start = m.start()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(content)
            sections.append((heading, start, end))
        if not sections:
            sections.append((source_title, 0, len(content)))

    chunks: list[DocumentChunkData] = []
    seq = 0
    for heading, sec_start, sec_end in sections:
        sec_text = content[sec_start:sec_end].strip()
        if not sec_text:
            continue
        actual_start = content.find(sec_text, sec_start, sec_end)
        if actual_start < 0:
            actual_start = sec_start

        if len(sec_text) <= max_chunk_chars:
            seq += 1
            digest = hashlib.sha256(sec_text.encode("utf-8")).hexdigest()[:16]
            chunks.append(
                DocumentChunkData(
                    chunk_id=f"{doc_id}::s{seq:02d}",
                    doc_id=doc_id,
                    source_file=source_file,
                    source_title=source_title,
                    section_heading=heading,
                    text=sec_text,
                    start_char=actual_start,
                    end_char=actual_start + len(sec_text),
                    sha256=digest,
                )
            )
            continue

        # Split long sections on blank-line paragraph boundaries with offset tracking.
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", sec_text) if p.strip()]
        buf: list[str] = []
        buf_start = actual_start
        cursor = actual_start

        def _flush(parts: list[str], start_pos: int, sec_heading: str = heading) -> None:
            nonlocal seq
            if not parts:
                return
            joined = "\n\n".join(parts)
            seq += 1
            digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]
            chunks.append(
                DocumentChunkData(
                    chunk_id=f"{doc_id}::s{seq:02d}",
                    doc_id=doc_id,
                    source_file=source_file,
                    source_title=source_title,
                    section_heading=sec_heading,
                    text=joined,
                    start_char=start_pos,
                    end_char=start_pos + len(joined),
                    sha256=digest,
                )
            )

        for para in paragraphs:
            found = content.find(para, cursor, sec_end)
            p_start = found if found >= 0 else cursor
            projected = len("\n\n".join([*buf, para])) if buf else len(para)
            if buf and projected > max_chunk_chars:
                _flush(buf, buf_start)
                buf = [para]
                buf_start = p_start
            else:
                if not buf:
                    buf_start = p_start
                buf.append(para)
            cursor = p_start + len(para)

        _flush(buf, buf_start)

    return chunks


def load_corpus_chunks(corpus_dir: Path, *, max_chunk_chars: int = 1200) -> list[DocumentChunkData]:
    """Load and chunk all Markdown regulatory documents from `corpus_dir` in deterministic order."""
    if not corpus_dir.is_dir():
        raise FileNotFoundError(f"Corpus directory not found: {corpus_dir}")
    all_chunks: list[DocumentChunkData] = []
    for md_file in sorted(corpus_dir.glob("*.md")):
        content = md_file.read_text(encoding="utf-8")
        doc_id = md_file.stem
        all_chunks.extend(
            chunk_markdown_document(
                content,
                doc_id=doc_id,
                source_file=md_file.name,
                max_chunk_chars=max_chunk_chars,
            )
        )
    return all_chunks
