"""Whole-paper search: page corpus loading, passage retrieval, attribution guard, exports.
Uses synthetic text only; real source text is never committed."""
from pathlib import Path
import json, sys, hashlib
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))

from paper2humanities import PaperAgent
from paper2humanities.page_corpus import (PageCorpus, PageCorpusError, normalize_page_text,
                                          detect_printed_pages, segment_passages)
from paper2humanities.runtime.retrieval import retrieve_passages
from paper2humanities.debate.evidence import retrieve_own_evidence
from paper2humanities.debate import DebateEngine, AgentRegistry
from paper2humanities.runtime.model_adapter import ModelAdapter, ModelResult

SHA="a"*64
PAGES=[
    {"pdf_page":1,"text":"집구시의 생성 원리  101\n집구시는 남의 시구를 모아 새 시를 이룬\n다. 이 논문은 그 생성 원리를 묻는다."},
    {"pdf_page":2,"text":"102  학술지 10\n소식은 집구를 놀이로 보았다. 그러나 문천상은\n 감옥에서 두보의 시구로 자신의 처지를 썼다. 차용은 애도의 형식이 되었다."},
    {"pdf_page":3,"text":"집구시의 생성 원리  103\n결론적으로 배치가 곧 생성이다. 출전 표기는 읽기의 문법이다."},
]

def _agent_json(tmp_path, corpus=None, ref=None):
    data={"paper_id":"jip","title":"집구시의 생성 원리","author":"필자","source":{"source_id":"s-jip","sha256":SHA},
          "concepts":[],"concept_aliases":{},
          "statements":[{"statement_id":"jip-s001","statement_type":"AUTHOR_CLAIM",
              "text":"배치가 곧 생성이라고 결론짓는다.","paper_id":"jip","source_id":"s-jip","author":"필자",
              "page":3,"evidence_span":"결론적으로 배치가 곧 생성이다.","citation":"p.3",
              "evidence_voice":"AUTHOR","review_status":"REVIEWED"}]}
    if corpus is not None: data["page_corpus"]=corpus
    if ref is not None: data["page_corpus_file"]=ref
    path=tmp_path/"jip-agent.json"
    path.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
    return path

def _corpus(**over):
    return {"schema_version":1,"paper_id":"jip","source_sha256":SHA,"pages":PAGES,**over}


def test_normalize_joins_korean_line_wraps_and_detached_punctuation():
    assert normalize_page_text("새 시를 이룬\n다. 다음\n문장") == "새 시를 이룬다. 다음문장"
    assert normalize_page_text("중시된다\n. 이제") == "중시된다. 이제"
    assert normalize_page_text("word\nnext") == "word next"

def test_printed_pages_detected_from_running_headers():
    assert detect_printed_pages(PAGES)=={1:101,2:102,3:103}
    assert detect_printed_pages([{"pdf_page":1,"text":"no header"},{"pdf_page":2,"text":"none"}])=={}

def test_passages_stay_on_one_page_and_have_stable_ids():
    passages=segment_passages("jip",PAGES)
    assert passages[0].passage_id=="jip-pg001-01"
    assert {p.pdf_page for p in passages}=={1,2,3}
    assert all(p.text for p in passages)

def test_embedded_corpus_loads_with_printed_pages(tmp_path):
    agent=PaperAgent.from_json(_agent_json(tmp_path,_corpus()))
    assert agent.page_corpus and agent.page_corpus.printed_page(2)==102

def test_corpus_for_other_source_is_ignored_and_reported(tmp_path):
    agent=PaperAgent.from_json(_agent_json(tmp_path,_corpus(source_sha256="b"*64)))
    assert agent.page_corpus is None and "source_sha256" in agent.page_corpus_problem

def test_external_corpus_file_and_env_dir(tmp_path,monkeypatch):
    (tmp_path/"jip.pages.json").write_text(json.dumps(_corpus(),ensure_ascii=False),encoding="utf-8")
    assert PaperAgent.from_json(_agent_json(tmp_path,ref="jip.pages.json")).page_corpus
    other=tmp_path/"other"; other.mkdir()
    (other/"jip.pages.json").write_text(json.dumps(_corpus(),ensure_ascii=False),encoding="utf-8")
    monkeypatch.setenv("P2H_PAGE_CORPUS_DIR",str(other))
    assert PaperAgent.from_json(_agent_json(tmp_path)).page_corpus

def test_no_corpus_is_not_an_error(tmp_path):
    agent=PaperAgent.from_json(_agent_json(tmp_path))
    assert agent.page_corpus is None and agent.page_corpus_problem is None
    assert retrieve_passages(agent,"문천상")==([],{"passages_available":False})

def test_passage_search_finds_page_without_approved_statement(tmp_path):
    agent=PaperAgent.from_json(_agent_json(tmp_path,_corpus()))
    hits,_=retrieve_passages(agent,"문천상은 감옥에서 무엇을 썼는가?")
    assert hits and hits[0].pdf_page==2 and hits[0].printed_page==102

def test_runtime_evidence_marks_passages_unreviewed_and_skips_duplicates(tmp_path):
    agent=PaperAgent.from_json(_agent_json(tmp_path,_corpus()))
    ev,trace=retrieve_own_evidence(agent,"배치가 곧 생성이다 문천상 감옥")
    reviewed=[e for e in ev if e["review_status"]=="REVIEWED"]
    unreviewed=[e for e in ev if e["review_status"]=="UNREVIEWED"]
    assert [e["statement_id"] for e in reviewed]==["jip-s001"]
    assert unreviewed and all(e["statement_type"]=="UNREVIEWED_PASSAGE" and e["evidence_voice"]=="UNKNOWN" for e in unreviewed)
    # the page-3 passage containing the approved span is not offered twice
    assert all("결론적으로 배치가 곧 생성이다" not in e["text"] for e in unreviewed)
    assert trace["full_text"]["skipped_as_covered_by_statement"]

def test_build_corpus_from_pdf_rejects_other_pdf(tmp_path):
    from paper2humanities.page_corpus import build_corpus_from_pdf
    pdf=tmp_path/"x.pdf"; pdf.write_bytes(b"%PDF-1.4 not the source")
    with pytest.raises(PageCorpusError,match="source_sha256"):
        build_corpus_from_pdf(pdf,"jip",SHA)


class PassageAdapter(ModelAdapter):
    """Cites the first unreviewed passage, typed as configured."""
    provider="fake"; model="fake"
    def __init__(self,statement_type): self.statement_type=statement_type
    def available(self): return True
    def generate_typed_turn(self,*,system_contract,payload):
        if payload.get("verification_only"):
            return ModelResult(json.dumps(payload["CANDIDATE_TURN"],ensure_ascii=False),"fake","fake",{},"x")
        ev=next(e for e in payload["OWN_EVIDENCE"] if e["review_status"]=="UNREVIEWED")
        obj={"text":"그 쪽의 서술에 따르면 차용은 애도의 형식이다.","statement_type":self.statement_type,
             "evidence_voice":"AUTHOR" if self.statement_type=="AUTHOR_CLAIM" else "UNKNOWN",
             "support_ids":[ev["statement_id"]],"pages":[ev["page"]],"relation_type":"QUALIFIES",
             "actor_paper":payload["agent_identity"]["paper_id"],"actor_edition_id":None,
             "action":payload["INPUT_ACTION"],"semantic_support":"SEMANTICALLY_SUPPORTED",
             "evidence_sufficiency":"SUFFICIENT","qualification":None,"evidence_span":ev["evidence_span"][:20],
             "thesis":"t","target_claim":None if payload.get("opponent_context") is None else "x",
             "stance_update":"MAINTAIN","unresolved_point":None,
             "claims":[{"text":"c","statement_type":self.statement_type,"support_ids":[ev["statement_id"]]}]}
        return ModelResult(json.dumps(obj,ensure_ascii=False),"fake","fake",{},"x")

def _registry(tmp_path):
    d=tmp_path/"agents"; d.mkdir()
    _agent_json(d,_corpus())
    lee=json.loads((ROOT/"fixtures"/"lee-aura-2019-agent.json").read_text(encoding="utf-8"))
    (d/"lee-aura-2019-agent.json").write_text(json.dumps(lee,ensure_ascii=False),encoding="utf-8")
    return AgentRegistry(d)

def test_interpretation_may_rest_on_unreviewed_passage(tmp_path):
    reg=_registry(tmp_path)
    engine=DebateEngine(reg,PassageAdapter("INTERPRETATION"))
    s=engine.create_session(["jip","lee-aura-2019"],"문천상은 감옥에서 차용으로 애도했는가",2)
    turn,_=engine.step(s)
    assert turn.verification_status=="VERIFIED"
    assert turn.unreviewed_support_ids==turn.support_ids
    assert turn.evidence[0]["printed_page"]==102

def test_author_claim_cannot_rest_on_unreviewed_passage(tmp_path):
    reg=_registry(tmp_path)
    engine=DebateEngine(reg,PassageAdapter("AUTHOR_CLAIM"))
    s=engine.create_session(["jip","lee-aura-2019"],"문천상은 감옥에서 차용으로 애도했는가",2)
    turn,trace=engine.step(s)
    assert turn.verification_status=="REJECTED"
    assert "unreviewed full-text passage" in trace["generation_or_verification_error"]

def test_exports_label_unreviewed_passages_and_printed_pages(tmp_path):
    from paper2humanities.exporting import DebateExporter
    from paper2humanities.exporting.service import UNREVIEWED_LABEL
    reg=_registry(tmp_path)
    engine=DebateEngine(reg,PassageAdapter("INTERPRETATION"))
    s=engine.create_session(["jip","lee-aura-2019"],"문천상은 감옥에서 차용으로 애도했는가",2)
    engine.step(s)
    exporter=DebateExporter(reg,None)
    for out in (exporter.build_markdown(s),exporter.build_html(s)):
        assert UNREVIEWED_LABEL in out and "printed p.102" in out

def test_registry_reports_full_text_coverage(tmp_path):
    rows={r["agent_id"]:r for r in _registry(tmp_path).describe()}
    assert rows["jip"]["full_text_pages"]==3 and rows["jip"]["full_text_problem"] is None
    assert rows["lee-aura-2019"]["full_text_pages"]==0
