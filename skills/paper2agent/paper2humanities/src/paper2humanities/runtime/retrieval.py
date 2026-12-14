from __future__ import annotations
from dataclasses import dataclass
import json, math, re
from pathlib import Path
from collections import Counter
from ..paper_agent import PaperAgent
from ..schema import StatementType

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_-]*|[가-힣]{2,}")
_LEGACY_ALIAS_PATH = Path(__file__).resolve().parents[3] / "fixtures" / "concept-aliases.json"

def _load_legacy_aliases() -> dict[str, frozenset[str]]:
    try:
        data = json.loads(_LEGACY_ALIAS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: frozenset(v) for k, v in (data.get("aliases") or {}).items()}

# Kept for backward compatibility; the table now lives in fixtures/concept-aliases.json.
ALIASES = _load_legacy_aliases()

# Korean particles/copula endings stripped to add a stem term ("집구시는" -> "집구시").
# The surface token is always kept, so exact matches still score.
_KO_SUFFIXES = tuple(sorted({
    "으로서", "으로써", "에서는", "에게서", "이라는", "이라고", "에서의", "으로의",
    "라는", "라고", "으로", "에서", "에게", "까지", "부터", "처럼", "보다", "과의", "와의",
    "에는", "에도", "이란", "이며", "이고", "이다", "만이", "들이", "들은", "들의", "들을",
    "은", "는", "이", "가", "을", "를", "의", "에", "와", "과", "도", "만", "로", "란", "들",
}, key=len, reverse=True))

def _ko_stem(token: str) -> str | None:
    for suffix in _KO_SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 2:
            return token[: -len(suffix)]
    return None

def agent_aliases(agent) -> dict[str, frozenset[str]]:
    """Per-agent aliases (agent JSON `concept_aliases`); legacy table only when undeclared."""
    own = getattr(agent, "concept_aliases", None)
    if own is None:
        return ALIASES
    return {k: frozenset(v) for k, v in own.items()}
@dataclass(frozen=True)
class RetrievalHit:
    statement_id: str
    score: float
    paper_id: str
    edition_id: str | None
    page: int | None
    evidence_span: str | None

def _terms(text: str, aliases: dict | None = None) -> set[str]:
    t=set()
    for m in TOKEN.finditer(text):
        tok=m.group(0).lower()
        t.add(tok)
        if "가" <= tok[0] <= "힣":
            stem=_ko_stem(tok)
            if stem: t.add(stem)
    low=text.lower()
    for key,vals in (ALIASES if aliases is None else aliases).items():
        if any(v in low for v in vals):
            t |= set(vals) | {key}
    return t

# `\b` fails before Hangul (Python treats 에/의 as word characters), so "V3에서"
# was not recognised. Use explicit ASCII-alphanumeric lookarounds instead.
_EDITION_PATTERNS = (
    (re.compile(r"(?<![a-z0-9])v\s?([23])(?![0-9a-z])"), None),
    (re.compile(r"(?<![0-9])(?:제\s?)?([23])\s?판"), None),
    (re.compile(r"\b(zweite|dritte)\s+fassung"), {"zweite": "2", "dritte": "3"}),
    (re.compile(r"\b(second|third)\s+(?:version|edition)"), {"second": "2", "third": "3"}),
)

def requested_editions(query: str) -> set[str]:
    """Editions named in a query, as {"v2", "v3"}."""
    low = query.lower()
    found = set()
    for pattern, words in _EDITION_PATTERNS:
        for m in pattern.finditer(low):
            num = words[m.group(1)] if words else m.group(1)
            found.add("v" + num)
    return found

def retrieve(agent: PaperAgent, query: str, limit: int=6, action: str="SOURCE_RETRIEVAL") -> tuple[list[RetrievalHit], dict]:
    edition = agent.edition_id or ""
    requested = requested_editions(query)
    # Block only when the query names editions and none of them is this agent's.
    # A comparison ("제2판과 제3판") lets each edition agent answer from its own edition.
    if edition and requested and not any(x in edition for x in requested):
        return [], {"query": query, "action": action, "candidate_statement_ids": [],
                    "candidate_scores": {}, "selected_statement_ids": [],
                    "selected_evidence": [], "rejected_candidates": [],
                    "requested_editions": sorted(requested),
                    "reason": "EDITION_MISMATCH"}
    aliases=agent_aliases(agent)
    q=_terms(query,aliases)
    rows=[]
    docs=list(agent.store.values())
    df=Counter()
    doc_terms={}
    for s in docs:
        terms=_terms(" ".join(filter(None,[s.text,s.evidence_span,s.section])),aliases)
        doc_terms[s.statement_id]=terms
        for x in terms: df[x]+=1
    n=max(1,len(docs))
    for s in docs:
        terms=doc_terms[s.statement_id]
        common=q & terms
        if not common:
            continue
        if action == "AUTHOR_ATTRIBUTION" and s.evidence_voice and s.evidence_voice.value != "AUTHOR":
            continue
        if action == "EXTERNAL_ATTRIBUTION" and s.evidence_voice and s.evidence_voice.value != "EXTERNAL":
            continue
        score=sum(math.log((n+1)/(df[x]+0.5))+1 for x in common)
        if s.statement_type in {StatementType.SOURCE_QUOTE,StatementType.AUTHOR_CLAIM}: score+=0.25
        if score>0:
            rows.append(RetrievalHit(s.statement_id,score,s.paper_id or agent.paper_id,s.edition_id,s.page,s.evidence_span))
    rows.sort(key=lambda h:(-h.score,h.statement_id))
    chosen=rows[:limit]
    trace={
        "query":query,
        "action":action,
        "candidate_statement_ids":[x.statement_id for x in rows],
        "candidate_scores":{x.statement_id:round(x.score,6) for x in rows},
        "selected_statement_ids":[x.statement_id for x in chosen],
        "selected_evidence":[{"statement_id":x.statement_id,"paper_id":x.paper_id,"page":x.page,"evidence_span":x.evidence_span,"edition_id":x.edition_id} for x in chosen],
        "rejected_candidates":[x.statement_id for x in rows[limit:]],
    }
    return chosen,trace


# --- full-text passages ---------------------------------------------------------
@dataclass(frozen=True)
class PassageHit:
    passage_id: str
    score: float
    pdf_page: int
    printed_page: int | None
    text: str

def _compact(text: str | None) -> str:
    return "".join((text or "").split())

def _passage_terms(agent, aliases) -> list[tuple[str, set[str], int]]:
    # Aliases are fixed per agent, so the corpus' term sets are computed once.
    corpus = agent.page_corpus
    key = tuple(sorted((k, tuple(sorted(v))) for k, v in aliases.items()))
    cache = getattr(corpus, "_term_cache", None)
    if cache is None or cache[0] != key:
        docs = [(p.passage_id, _terms(p.text, aliases), len(p.text)) for p in corpus.passages]
        cache = (key, docs)
        corpus._term_cache = cache
    return cache[1]

def retrieve_passages(agent, query: str, limit: int = 4,
                      exclude_spans: tuple[str, ...] = ()) -> tuple[list[PassageHit], dict]:
    """Search the agent's unreviewed full text. Passages that already contain a selected
    approved statement's span are skipped (the statement is the better evidence)."""
    from ..page_corpus import bm25_rank
    corpus = getattr(agent, "page_corpus", None)
    if corpus is None or limit <= 0:
        return [], {"passages_available": False}
    edition = agent.edition_id or ""
    requested = requested_editions(query)
    if edition and requested and not any(x in edition for x in requested):
        return [], {"passages_available": True, "reason": "EDITION_MISMATCH"}
    aliases = agent_aliases(agent)
    ranked = bm25_rank(_terms(query, aliases), _passage_terms(agent, aliases))
    excluded = [_compact(s) for s in exclude_spans if s]
    hits, skipped = [], []
    for pid, score in ranked:
        passage = corpus.by_id[pid]
        compact = _compact(passage.text)
        if any(span and span in compact for span in excluded):
            skipped.append(pid)
            continue
        hits.append(PassageHit(pid, score, passage.pdf_page, passage.printed_page, passage.text))
        if len(hits) >= limit:
            break
    return hits, {"passages_available": True,
                  "passage_candidate_count": len(ranked),
                  "selected_passage_ids": [h.passage_id for h in hits],
                  "passage_scores": {h.passage_id: round(h.score, 6) for h in hits},
                  "skipped_as_covered_by_statement": skipped[:20]}
