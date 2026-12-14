from __future__ import annotations
from ..runtime.retrieval import retrieve, retrieve_passages

def build_retrieval_query(topic: str, active_issue: str|None, opponent_text: str|None, action: str) -> str:
    parts=[topic]
    if active_issue: parts.append(active_issue)
    if opponent_text: parts.append(opponent_text)
    parts.append(action)
    return "\n".join(p for p in parts if p)

def retrieve_own_evidence(agent, query: str, limit: int=6, passage_limit: int=4):
    """Approved statements first; then unreviewed full-text passages from the same source.

    Passages are marked statement_type=UNREVIEWED_PASSAGE, evidence_voice=UNKNOWN,
    review_status=UNREVIEWED. They can support interpretation/critique/synthesis but never
    an AUTHOR_CLAIM or SOURCE_QUOTE (enforced in agent_runtime).
    """
    hits,trace=retrieve(agent,query,limit=limit,action="SOURCE_RETRIEVAL")
    corpus=getattr(agent,"page_corpus",None)
    evidence=[]
    for h in hits:
        s=agent.store.get(h.statement_id)
        if h.page is None or not h.evidence_span: continue
        if s.paper_id != agent.paper_id or s.source_id != agent.source_id or s.edition_id != agent.edition_id:
            continue
        evidence.append({"statement_id":h.statement_id,"paper_id":s.paper_id,"source_id":s.source_id,
                         "edition_id":s.edition_id,"page":s.page,
                         "printed_page":corpus.printed_page(s.page) if corpus else None,
                         "text":s.text,
                         "evidence_span":s.evidence_span,"citation":s.citation,
                         "statement_type":s.statement_type.value,
                         "evidence_voice":s.evidence_voice.value if s.evidence_voice else "UNKNOWN",
                         "review_status":"REVIEWED"})
    if trace.get("reason")=="EDITION_MISMATCH":
        return evidence,trace
    passages,ptrace=retrieve_passages(agent,query,limit=passage_limit,
                                      exclude_spans=tuple(e["evidence_span"] for e in evidence))
    for p in passages:
        printed=f", printed p.{p.printed_page}" if p.printed_page else ""
        evidence.append({"statement_id":p.passage_id,"paper_id":agent.paper_id,"source_id":agent.source_id,
                         "edition_id":agent.edition_id,"page":p.pdf_page,"printed_page":p.printed_page,
                         "text":p.text,"evidence_span":p.text,
                         "citation":f"PDF p.{p.pdf_page}{printed} (unreviewed full-text passage)",
                         "statement_type":"UNREVIEWED_PASSAGE","evidence_voice":"UNKNOWN",
                         "review_status":"UNREVIEWED"})
    return evidence,{**trace,"full_text":ptrace}
