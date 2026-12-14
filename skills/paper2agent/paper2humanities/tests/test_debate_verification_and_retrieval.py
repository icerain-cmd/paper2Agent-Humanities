"""Regression tests for: independent turn verification, evidence-span checking,
Korean particle-aware retrieval with per-agent aliases, and closing-round preservation."""
from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))

from paper2humanities.debate import AgentRegistry, DebateEngine, DebateAction
from paper2humanities.debate.orchestrator import DebateOrchestrator
from paper2humanities.runtime.model_adapter import ModelAdapter, ModelResult
from paper2humanities.runtime.retrieval import retrieve, _terms
from paper2humanities.paper_agent import PaperAgent


def _turn(payload, span=None, support="SEMANTICALLY_SUPPORTED"):
    ev=payload["OWN_EVIDENCE"][0]
    action=payload["INPUT_ACTION"]
    st={"CRITIQUE":"CRITIQUE","RESPONSE":"INTERPRETATION","RESEARCH_QUESTION":"AI_SYNTHESIS",
        "SYNTHESIS":"AI_SYNTHESIS"}.get(action,"INTERPRETATION")
    return {
        "text":"grounded turn","statement_type":st,"evidence_voice":ev["evidence_voice"],
        "support_ids":[ev["statement_id"]],"pages":[ev["page"]],"relation_type":"QUALIFIES",
        "actor_paper":payload["agent_identity"]["paper_id"],
        "actor_edition_id":payload["agent_identity"]["edition_id"],"action":action,
        "semantic_support":support,"evidence_sufficiency":"SUFFICIENT","qualification":None,
        "evidence_span":ev["evidence_span"] if span is None else span,
        "thesis":"thesis","target_claim":None if payload.get("opponent_context") is None else "target",
        "stance_update":"MAINTAIN","unresolved_point":None,
        "claims":[{"text":"grounded","statement_type":"INTERPRETATION","support_ids":[ev["statement_id"]]}],
    }

def _abstain(payload):
    return {"text":"근거 부족","statement_type":"UNRESOLVED","evidence_voice":"UNKNOWN","support_ids":[],
            "pages":[],"relation_type":"UNRESOLVED","actor_paper":payload["agent_identity"]["paper_id"],
            "actor_edition_id":payload["agent_identity"]["edition_id"],"action":payload["INPUT_ACTION"],
            "semantic_support":"UNSUPPORTED","evidence_span":None}

class ScriptedAdapter(ModelAdapter):
    """Generator always claims support; verifier behaviour is configurable."""
    provider="fake"; model="fake"
    def __init__(self, verifier="pass", span=None):
        self.verifier, self.span, self.calls = verifier, span, []
    def available(self): return True
    def generate_typed_turn(self, *, system_contract, payload):
        is_verifier=bool(payload.get("verification_only"))
        self.calls.append("verify" if is_verifier else "generate")
        if not is_verifier:
            obj=_turn(payload, span=self.span)
        elif self.verifier=="reject":
            obj=_abstain(payload)
        elif self.verifier=="partial":
            obj={**payload["CANDIDATE_TURN"],"semantic_support":"PARTIALLY_SUPPORTED",
                 "qualification":"second clause not in evidence"}
        elif self.verifier=="crash":
            raise RuntimeError("verifier runtime down")
        else:
            obj=dict(payload["CANDIDATE_TURN"])
        return ModelResult(json.dumps(obj,ensure_ascii=False),self.provider,self.model,{},"x")

def _engine(adapter, verify=True):
    return DebateEngine(AgentRegistry(ROOT/"fixtures"),adapter,verify=verify)

def _one_turn(adapter, verify=True):
    engine=_engine(adapter, verify)
    s=engine.create_session(["benjamin-artwork-v2","lee-aura-2019"],"아우라와 기술적 복제",2)
    turn,trace=engine.step(s)
    return turn,trace


def test_verifier_runs_and_passes_supported_turn():
    adapter=ScriptedAdapter("pass")
    turn,trace=_one_turn(adapter)
    assert adapter.calls==["generate","verify"]
    assert turn.verification_status=="VERIFIED" and turn.semantic_support=="SEMANTICALLY_SUPPORTED"
    assert trace["independent_verification"]["status"]=="SEMANTICALLY_SUPPORTED"

def test_verifier_rejection_blocks_self_reported_support():
    turn,trace=_one_turn(ScriptedAdapter("reject"))
    assert turn.verification_status=="REJECTED" and not turn.support_ids
    assert trace["independent_verification"]["self_reported"]=="SEMANTICALLY_SUPPORTED"

def test_verifier_partial_support_adds_qualification():
    turn,_=_one_turn(ScriptedAdapter("partial"))
    assert turn.verification_status=="PARTIAL" and turn.semantic_support=="PARTIALLY_SUPPORTED"
    assert "second clause" in turn.verifier_note

def test_verifier_failure_fails_closed():
    turn,trace=_one_turn(ScriptedAdapter("crash"))
    assert turn.verification_status=="REJECTED"
    assert trace["independent_verification"]["status"]=="UNAVAILABLE"

def test_verify_can_be_disabled_explicitly():
    adapter=ScriptedAdapter("reject")
    turn,trace=_one_turn(adapter, verify=False)
    assert adapter.calls==["generate"] and turn.verification_status=="UNVERIFIED"
    assert "self-assessment" in turn.verifier_note
    assert trace["independent_verification"]["status"]=="SKIPPED"

def test_fabricated_evidence_span_is_rejected():
    turn,trace=_one_turn(ScriptedAdapter("pass",span="원문에 없는 그럴듯한 문장을 지어냈다"))
    assert turn.verification_status=="REJECTED"
    assert "evidence_span" in trace["generation_or_verification_error"]


def test_korean_particles_do_not_block_matching():
    a=_terms("집구시는 기존 시구를 재배치한다", {})
    b=_terms("집구시의 생성 원리", {})
    assert "집구시" in a & b
    assert "기존" in a and "시구" in a

def _generic_agent(aliases):
    data={"paper_id":"p","title":"t","author":"a","source":{"source_id":"s","sha256":"0"*64},
          "concepts":[],"statements":[{"statement_id":"p-s001","statement_type":"AUTHOR_CLAIM",
          "text":"집구시는 남의 시구를 모아 새 시를 이룬다.","paper_id":"p","source_id":"s","author":"a",
          "page":3,"evidence_span":"집구시는 남의 시구를 모아","citation":"p.3","evidence_voice":"AUTHOR",
          "review_status":"REVIEWED"}]}
    if aliases is not None: data["concept_aliases"]=aliases
    return data

def test_new_paper_retrieval_with_particles_and_own_aliases(tmp_path):
    path=tmp_path/"p-agent.json"
    path.write_text(json.dumps(_generic_agent({"collage poetry":["집구","collage poem"]}),ensure_ascii=False),encoding="utf-8")
    agent=PaperAgent.from_json(path)
    hits,_=retrieve(agent,"집구시의 생성 방식은?")
    assert [h.statement_id for h in hits]==["p-s001"]
    hits,_=retrieve(agent,"How does a collage poem work?")
    assert [h.statement_id for h in hits]==["p-s001"]

def test_declared_empty_aliases_do_not_inherit_benjamin_table(tmp_path):
    path=tmp_path/"p-agent.json"
    path.write_text(json.dumps(_generic_agent({}),ensure_ascii=False),encoding="utf-8")
    agent=PaperAgent.from_json(path)
    assert agent.concept_aliases=={}
    assert "aura" not in _terms("아우라", {})


def test_every_turn_budget_keeps_a_closing_round():
    o=DebateOrchestrator()
    for n in (2,3):
        for turns in range(2*n,22):
            actions=[step[1] for step in o.plan(n,turns)][:turns]
            assert actions.count(DebateAction.CLOSING)==n, (n,turns)
            assert actions[-n:]==[DebateAction.CLOSING]*n, (n,turns)
            assert actions[:n]==[DebateAction.POSITION]*n

def test_cli_default_eight_turns_ends_with_closings():
    engine=_engine(ScriptedAdapter("pass"))
    s=engine.create_session(["benjamin-artwork-v2","lee-aura-2019"],"아우라와 기술적 복제",8)
    engine.run(s)
    assert [t.action.value for t in s.turns[-2:]]==["CLOSING","CLOSING"]


# --- edition detection (Korean particles, comparisons) ---------------------
from paper2humanities.runtime.retrieval import requested_editions
import pytest

@pytest.mark.parametrize("query,expected",[
    ("V3 아우라",{"v3"}), ("V3에서 아우라",{"v3"}), ("v2의 기술 개념",{"v2"}),
    ("제2판과 제3판의 아우라 비교",{"v2","v3"}), ("3판의 아우라",{"v3"}),
    ("dritte Fassung Aura",{"v3"}), ("second version aura",{"v2"}),
    ("2023년 아우라 논의",set()), ("아우라",set()),
])
def test_requested_editions(query,expected):
    assert requested_editions(query)==expected

def _benjamin(ed):
    return PaperAgent.from_json(ROOT/"fixtures"/f"benjamin-artwork-{ed}-agent.json")

def test_edition_with_particle_blocks_other_edition():
    hits,trace=retrieve(_benjamin("v2"),"V3에서 아우라")
    assert hits==[] and trace["reason"]=="EDITION_MISMATCH"
    assert retrieve(_benjamin("v3"),"V3에서 아우라")[0]

def test_edition_comparison_lets_each_edition_answer_from_itself():
    q="제2판과 제3판의 아우라 비교"
    for ed in ("v2","v3"):
        hits,_=retrieve(_benjamin(ed),q)
        assert hits and all(h.edition_id==f"benjamin-artwork-{ed}" for h in hits)


# --- verification status reaches exports --------------------------------------
def test_exports_show_partial_and_unverified_status_with_notes():
    from paper2humanities.exporting import DebateExporter
    from paper2humanities.exporting.service import VERIFICATION_LABELS
    reg=AgentRegistry(ROOT/"fixtures")
    partial_engine=_engine(ScriptedAdapter("partial"))
    s=partial_engine.create_session(["benjamin-artwork-v2","lee-aura-2019"],"아우라와 기술적 복제",2)
    partial_engine.step(s)
    unverified_engine=_engine(ScriptedAdapter("pass"),verify=False)
    unverified_engine.step(s)
    assert [t.verification_status for t in s.turns]==["PARTIAL","UNVERIFIED"]
    exporter=DebateExporter(reg,None)
    md=exporter.build_markdown(s)
    html=exporter.build_html(s)
    for out in (md,html):
        assert "PARTIAL" in out and "UNVERIFIED" in out
        assert "second clause not in evidence" in out
        assert "self-assessment" in out
        assert VERIFICATION_LABELS["UNVERIFIED"] in out
    assert "**Verification:** PASS" not in md


# --- live-run findings (2026-12-15) ----------------------------------------------
class ReasonAdapter(ScriptedAdapter):
    """Verifier rejects with the reason in text (UNRESOLVED shape forbids qualification)."""
    def __init__(self, **kw):
        super().__init__("reject", **kw); self.verifier_payloads=[]
    def generate_typed_turn(self, *, system_contract, payload):
        if payload.get("verification_only"):
            self.verifier_payloads.append(payload)
            obj={**_abstain(payload),"text":"'상대는 X라고 주장한다' 외의 둘째 문장은 인용 근거에 없다."}
            return ModelResult(json.dumps(obj,ensure_ascii=False),"fake","fake",{},"x")
        return super().generate_typed_turn(system_contract=system_contract,payload=payload)

def test_verifier_rejection_keeps_reason_and_withheld_candidate():
    adapter=ReasonAdapter()
    turn,trace=_one_turn(adapter)
    assert turn.verification_status=="REJECTED"
    assert "인용 근거에 없다" in turn.verifier_note
    assert "인용 근거에 없다" in trace["independent_verification"]["note"]
    assert turn.withheld_candidate["text"]=="grounded turn"
    assert turn.withheld_candidate["self_reported_support"]=="SEMANTICALLY_SUPPORTED"
    assert turn.text!="grounded turn"          # never published as the turn text

def test_structural_rejection_keeps_withheld_candidate():
    turn,trace=_one_turn(ScriptedAdapter("pass",span="원문에 없는 그럴듯한 문장을 지어냈다"))
    assert turn.verification_status=="REJECTED"
    assert turn.withheld_candidate["text"]=="grounded turn"
    assert turn.verifier_note.startswith("structural check")

def test_verifier_sees_opponent_turn_for_critique():
    adapter=ReasonAdapter()
    engine=_engine(adapter)
    s=engine.create_session(["benjamin-artwork-v2","lee-aura-2019"],"아우라와 기술적 복제",4)
    engine.step(s); engine.step(s); engine.step(s)       # turn 3 is a CRITIQUE
    first, critique = adapter.verifier_payloads[0], adapter.verifier_payloads[2]
    assert first["OPPONENT_CONTEXT"] is None
    assert critique["OPPONENT_CONTEXT"]["turn_id"]=="turn-002"
    assert critique["OPPONENT_CONTEXT"]["speaker_agent_id"]=="lee-aura-2019"

def test_withheld_candidate_reaches_exports():
    from paper2humanities.exporting import DebateExporter
    adapter=ReasonAdapter()
    engine=_engine(adapter)
    s=engine.create_session(["benjamin-artwork-v2","lee-aura-2019"],"아우라와 기술적 복제",2)
    engine.step(s)
    exporter=DebateExporter(AgentRegistry(ROOT/"fixtures"),None)
    for out in (exporter.build_markdown(s),exporter.build_html(s)):
        assert "Withheld candidate" in out and "grounded turn" in out and "인용 근거에 없다" in out


def _lee():
    return PaperAgent.from_json(ROOT/"fixtures"/"lee-aura-2019-agent.json")

def test_forbidden_term_from_question_may_be_denied():
    lee=_lee()
    q="이 논문에서 기계세(Mechanocene)가 제3기술의 역사적 단계로 제시되는가?"
    lee.validate_output_text("이 논문은 기계세를 제시하지 않는다.",context_text=q,author_attributed=False)

def test_forbidden_term_still_blocked_when_not_introduced_or_author_attributed():
    lee=_lee()
    with pytest.raises(ValueError,match="boundary"):
        lee.validate_output_text("이 논문은 기계세를 예고한다.",context_text="아우라란 무엇인가",author_attributed=False)
    with pytest.raises(ValueError,match="boundary"):
        lee.validate_output_text("이용욱은 기계세를 말한다.",context_text="기계세가 나오는가",author_attributed=True)
    with pytest.raises(ValueError,match="boundary"):
        lee.validate_output_text("기계세")          # legacy callers keep the strict rule
