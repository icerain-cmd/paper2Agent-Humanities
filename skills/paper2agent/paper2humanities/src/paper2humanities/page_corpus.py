"""Full-text page corpus: search the whole paper, not only the approved statements.

Approved statements (REVIEWED, typed, voice-attributed) stay the primary evidence.
The page corpus adds *unreviewed* passages cut from the source's page text so that a
question about a page with no approved statement can still find its evidence.

Unreviewed passages carry ``review_status="UNREVIEWED"`` and ``evidence_voice="UNKNOWN"``:
the runtime never lets them ground an AUTHOR_CLAIM or SOURCE_QUOTE, because nobody has
checked whether a passage is the author's own voice or a quotation of someone else.

Corpus file format (JSON)::

    {"schema_version": 1, "paper_id": "...", "source_sha256": "<sha of the source PDF>",
     "pages": [{"pdf_page": 1, "printed_page": 247, "text": "..."}, ...]}

The source text of a private or copyrighted paper should not be committed. Keep the file
next to the agent JSON (``page_corpus_file``) or in ``P2H_PAGE_CORPUS_DIR`` as
``<paper_id>.pages.json``; the corpus is loaded only when its ``source_sha256`` matches the
agent's source hash.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
import math
import os
import re
from pathlib import Path

SCHEMA_VERSION = 1
_HANGUL = re.compile(r"[가-힣]")
# Sentence end: . ? ! (also after a closing quote/footnote number) followed by space or end.
_SENTENCE_END = re.compile(r"(?<=[.?!。])(?:[”’\"')\]]|\d{1,3}\))*\s+")
# Running header such as "기술편집시대 아우라 연구의 방향성  257" or "258  국어국문학 188".
_HEADER_NUMBER = re.compile(r"^\s*(\d{1,4})\s{1,}\S|\S\s{1,}(\d{1,4})\s*$")


class PageCorpusError(ValueError):
    pass


@dataclass(frozen=True)
class Passage:
    passage_id: str
    pdf_page: int
    printed_page: int | None
    text: str


def normalize_page_text(text: str) -> str:
    """Join PDF line wraps. Korean words are often split across lines without a space
    ("영사\\n기의"), so a break between two Hangul characters joins without a space."""
    lines = [ln.rstrip("\r") for ln in (text or "").replace("\x00", "").split("\n")]
    out = ""
    for line in lines:
        if not out:
            out = line.strip()
            continue
        stripped = line.strip()
        if not stripped:
            continue
        if line.startswith(" ") or out.endswith(" "):
            out = out.rstrip() + " " + stripped
        elif (_HANGUL.match(out[-1:]) and _HANGUL.match(stripped[:1])) or stripped[:1] in ".,;:)]」』”’!?":
            out += stripped
        else:
            out += " " + stripped
    return " ".join(out.split())


def detect_printed_pages(pages: list[dict]) -> dict[int, int]:
    """Infer printed page numbers from running headers/footers.

    Takes the number on the first or last line of each page, computes printed - pdf_page,
    and accepts the most common offset only if at least half of the pages agree.
    """
    offsets: Counter[int] = Counter()
    for page in pages:
        lines = [ln.strip() for ln in (page.get("text") or "").splitlines() if ln.strip()]
        for line in (lines[:1] + lines[-1:]):
            m = _HEADER_NUMBER.search(line)
            if not m:
                continue
            number = int(m.group(1) or m.group(2))
            if number >= page["pdf_page"]:
                offsets[number - page["pdf_page"]] += 1
                break
    if not offsets or not pages:
        return {}
    offset, votes = offsets.most_common(1)[0]
    if votes * 2 < len(pages):
        return {}
    return {p["pdf_page"]: p["pdf_page"] + offset for p in pages}


def _sentences(text: str) -> list[str]:
    parts = [s.strip() for s in _SENTENCE_END.split(text) if s and s.strip()]
    return parts


def segment_passages(paper_id: str, pages: list[dict], window: int = 3, stride: int = 2,
                     max_chars: int = 600) -> list[Passage]:
    """Cut each page into overlapping windows of sentences. Passages never cross pages, so
    every passage has exactly one page for citation."""
    passages: list[Passage] = []
    for page in pages:
        text = normalize_page_text(page.get("text") or "")
        if not text:
            continue
        sents = _sentences(text) or [text]
        k = 0
        start = 0
        while start < len(sents):
            chunk = " ".join(sents[start:start + window]).strip()
            if len(chunk) > max_chars:
                chunk = chunk[:max_chars].rsplit(" ", 1)[0]
            if chunk:
                k += 1
                passages.append(Passage(f"{paper_id}-pg{page['pdf_page']:03d}-{k:02d}",
                                        int(page["pdf_page"]), page.get("printed_page"), chunk))
            if start + window >= len(sents):
                break
            start += stride
    return passages


class PageCorpus:
    def __init__(self, paper_id: str, source_sha256: str, pages: list[dict]):
        if not pages:
            raise PageCorpusError("page corpus has no pages")
        clean = []
        for p in pages:
            if not isinstance(p.get("pdf_page"), int) or p["pdf_page"] < 1 or not isinstance(p.get("text"), str):
                raise PageCorpusError("each page needs a positive integer pdf_page and text")
            clean.append({"pdf_page": p["pdf_page"], "printed_page": p.get("printed_page"), "text": p["text"]})
        if not any(p["printed_page"] for p in clean):
            printed = detect_printed_pages(clean)
            for p in clean:
                p["printed_page"] = printed.get(p["pdf_page"])
        self.paper_id = paper_id
        self.source_sha256 = source_sha256
        self.pages = clean
        self.passages = segment_passages(paper_id, clean)
        self.by_id = {p.passage_id: p for p in self.passages}

    def printed_page(self, pdf_page: int) -> int | None:
        for p in self.pages:
            if p["pdf_page"] == pdf_page:
                return p["printed_page"]
        return None

    @classmethod
    def from_dict(cls, data: dict, *, expected_paper_id: str, expected_sha256: str) -> "PageCorpus":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise PageCorpusError("unsupported page corpus schema_version")
        if data.get("paper_id") != expected_paper_id:
            raise PageCorpusError("page corpus belongs to a different paper")
        if data.get("source_sha256") != expected_sha256:
            raise PageCorpusError("page corpus source_sha256 does not match the agent source")
        return cls(expected_paper_id, expected_sha256, list(data.get("pages") or []))

    def to_dict(self) -> dict:
        return {"schema_version": SCHEMA_VERSION, "paper_id": self.paper_id,
                "source_sha256": self.source_sha256, "pages": self.pages}


def load_page_corpus(agent_data: dict, agent_path: Path | None) -> tuple["PageCorpus | None", str | None]:
    """Return (corpus, problem). A missing corpus is not an error; a mismatched one is
    reported and ignored so the agent still works on approved statements."""
    paper_id = agent_data["paper_id"]
    sha = agent_data["source"]["sha256"]
    embedded = agent_data.get("page_corpus")
    candidates: list[tuple[str, dict | Path]] = []
    if isinstance(embedded, dict):
        candidates.append(("embedded", embedded))
    ref = agent_data.get("page_corpus_file")
    if ref and agent_path is not None:
        candidates.append(("page_corpus_file", (agent_path.parent / ref)))
    env_dir = os.environ.get("P2H_PAGE_CORPUS_DIR")
    if env_dir:
        candidates.append(("P2H_PAGE_CORPUS_DIR", Path(env_dir) / f"{paper_id}.pages.json"))
    for origin, item in candidates:
        if isinstance(item, Path):
            if not item.is_file():
                continue
            try:
                item = json.loads(item.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                return None, f"{origin}: unreadable page corpus ({type(exc).__name__})"
        try:
            return PageCorpus.from_dict(item, expected_paper_id=paper_id, expected_sha256=sha), None
        except PageCorpusError as exc:
            return None, f"{origin}: {exc}"
    return None, None


def build_corpus_from_pdf(pdf_path: Path, paper_id: str, source_sha256: str) -> PageCorpus:
    import hashlib
    from pypdf import PdfReader
    data = Path(pdf_path).read_bytes()
    if hashlib.sha256(data).hexdigest() != source_sha256:
        raise PageCorpusError("PDF does not match the agent's source_sha256")
    reader = PdfReader(str(pdf_path))
    pages = [{"pdf_page": i, "text": (page.extract_text() or "")} for i, page in enumerate(reader.pages, 1)]
    return PageCorpus(paper_id, source_sha256, pages)


def bm25_rank(query_terms: set[str], docs: list[tuple[str, set[str], int]], k1: float = 1.2,
              b: float = 0.75) -> list[tuple[str, float]]:
    """docs: (doc_id, term set, length). Term sets, not counts: passages are short."""
    n = max(1, len(docs))
    df: Counter[str] = Counter()
    for _, terms, _ in docs:
        df.update(terms)
    avg = sum(length for *_, length in docs) / n if docs else 1
    scored = []
    for doc_id, terms, length in docs:
        common = query_terms & terms
        if not common:
            continue
        norm = k1 * (1 - b + b * length / max(1, avg))
        score = sum(math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5)) * (k1 + 1) / (1 + norm) for t in common)
        scored.append((doc_id, score))
    scored.sort(key=lambda x: (-x[1], x[0]))
    return scored
