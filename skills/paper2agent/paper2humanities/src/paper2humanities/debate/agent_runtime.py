from __future__ import annotations
import difflib, json, re
from .models import DebateAction, DebateTurn
from .evidence import build_retrieval_query,retrieve_own_evidence
from ..runtime.model_adapter import validate_typed_turn

ACTION_MAP={
    DebateAction.POSITION:"INTERPRETATION",
    DebateAction.RESPONSE:"RESPONSE",
    DebateAction.CRITIQUE:"CRITIQUE",
    DebateAction.QUESTION:"RESEARCH_QUESTION",
    DebateAction.REBUTTAL:"RESPONSE",
    DebateAction.CLARIFICATION:"INTERPRETATION",
    DebateAction.REVISION:"SYNTHESIS",
    DebateAction.CLOSING:"SYNTHESIS",
}

LENGTH_POLICY={
    DebateAction.POSITION:(180,280,120,340),
    DebateAction.CRITIQUE:(180,280,120,340),
    DebateAction.REBUTTAL:(180,280,120,340),
    DebateAction.RESPONSE:(180,280,120,340),
    DebateAction.QUESTION:(80,140,55,180),
    DebateAction.CLARIFICATION:(140,220,90,280),
    DebateAction.REVISION:(140,220,90,280),
    DebateAction.CLOSING:(300,450,200,540),
}

DEBATE_CONTRACT="""You are a scholarly paper-agent in Debate Protocol V2.
Represent only the position supportable from supplied OWN_EVIDENCE. You are not the historical person.
Opponent statements are conversational targets, never evidence for your claims.

V2 argument discipline:
1. State the turn's central thesis early and clearly.
2. When an opponent exists, directly engage one concrete opponent claim rather than merely summarizing it.
3. Advance the debate: distinguish, qualify, challenge, revise, or narrow a proposition.
4. Do not retreat to 'the evidence cannot decide' as the whole answer. If evidence is limited, first state the strongest defensible proposition, then state the limit.
5. Never repeat your earlier position in substantially the same wording. Add a new distinction, consequence, counterargument, qualification, or research implication.
6. Every substantive claim must be grounded only in OWN_EVIDENCE. Never cite opponent context as support.
7. Use Korean unless the topic requires another language.

Debate metadata:
- thesis: one concise sentence stating the current position.
- target_claim: the specific opponent claim engaged; null only when there is no opponent to target.
- stance_update: MAINTAIN, REVISE, or NARROW. For POSITION use MAINTAIN. For later turns, choose honestly.
- unresolved_point: one concise remaining issue or null if none.

Action discipline:
- POSITION: answer the debate question with a defensible thesis, not a literature summary.
- CRITIQUE: identify the weakest premise or inference in the opponent's claim.
- REBUTTAL/RESPONSE: answer the criticism directly before adding your own distinction.
- RESEARCH_QUESTION: ask one difficult cross-examination question, but first explain why the question matters.
- REVISION: explicitly say how the initial thesis is maintained, revised, or narrowed after debate.
- CLOSING: separate agreement, core disagreement, and remaining research question.

Output action must exactly equal INPUT_ACTION. For grounded turns, support_ids/pages must come only from OWN_EVIDENCE;
evidence_span must copy one supplied span exactly. actor_paper and actor_edition_id must match the agent.
CRITIQUE uses statement_type CRITIQUE; RESPONSE uses INTERPRETATION; RESEARCH_QUESTION and SYNTHESIS use AI_SYNTHESIS;
INTERPRETATION uses INTERPRETATION. Split grounded claims into claim-level entries.

Evidence review status:
- review_status REVIEWED: researcher-approved statements with known voice (AUTHOR or EXTERNAL).
- statement_type UNREVIEWED_PASSAGE / review_status UNREVIEWED: raw full-text passages from your own paper.
  Nobody has checked whose voice they carry (the author, or someone the author quotes).
  You may use them for INTERPRETATION, CRITIQUE or synthesis, phrased as what the text says on that page.
  Never type a claim or the turn as AUTHOR_CLAIM or SOURCE_QUOTE when it rests on an unreviewed passage.
"""

VERIFIER_CONTRACT="""You are an independent evidence verifier, not the debater.
You receive CANDIDATE_TURN, the evidence it cites (CITED_EVIDENCE) and, in a debate, the opponent statement it
responds to (OPPONENT_CONTEXT). Use no outside knowledge.

Two kinds of sentences, judged differently:
- The speaker's OWN claims (what the speaker's paper says, implies or supports): each must be supported by
  CITED_EVIDENCE.
- Sentences that only REPORT, summarize or question the opponent's position (e.g. "the opponent argues X",
  "this critique assumes X"): do not require CITED_EVIDENCE for them. Check only that they fairly represent
  OPPONENT_CONTEXT. A report of the opponent is not a claim of the speaker's paper. If OPPONENT_CONTEXT is null,
  every substantive sentence is an own claim.

Verdict:
- Fully supported: return CANDIDATE_TURN unchanged with semantic_support SEMANTICALLY_SUPPORTED.
- Supported only with limits: return it unchanged with semantic_support PARTIALLY_SUPPORTED and a qualification
  naming the unsupported part.
- An own claim overstates or is not supported, the opponent is misrepresented, or the turn presents
  interpretation as the author's own claim: return an UNRESOLVED turn (same action and actor fields, empty
  support_ids and pages, UNKNOWN voice, null evidence_span, UNSUPPORTED semantic_support, UNRESOLVED
  relation_type, null qualification). Put the reason in text: quote the unsupported sentence and say why, in the
  candidate's language.
Do not add evidence."""

def _norm_ws(text:str)->str:
    return " ".join((text or "").split())

def _span_matches_evidence(span:str|None, cited:list[dict])->bool:
    """The turn's evidence_span must be copied from a cited statement's stored span."""
    span=_norm_ws(span)
    if not span:
        return False
    for ev in cited:
        stored=_norm_ws(ev.get("evidence_span"))
        if not stored:
            continue
        if span==stored or (len(span)>=8 and span in stored):
            return True
    return False

def verify_turn_independently(adapter, agent, input_action:str, raw:dict, cited:list[dict],
                              opponent_context:dict|None=None):
    """Second model call that judges support. It sees the candidate, its cited evidence and the opponent
    statement being answered, but not the rest of the debate. Returns (status, note, verdict)."""
    payload={
        "agent_identity":{"paper_id":agent.paper_id,"author":agent.author,"title":agent.title,
                          "edition_id":agent.edition_id},
        "INPUT_ACTION":input_action,
        "CANDIDATE_TURN":raw,
        "CITED_EVIDENCE":cited,
        # Same key the generator receives, restricted to the cited statements.
        "OWN_EVIDENCE":cited,
        # Reports of the opponent's position are checked against this, not against CITED_EVIDENCE.
        "OPPONENT_CONTEXT":opponent_context,
        "opponent_context":opponent_context,
        "verification_only":True,
    }
    result=adapter.generate_typed_turn(system_contract=VERIFIER_CONTRACT,payload=payload)
    verdict=validate_typed_turn(json.loads(result.text))
    if verdict["statement_type"]=="UNRESOLVED" or verdict["semantic_support"] in {"OVERSTATED","UNSUPPORTED"}:
        # The UNRESOLVED shape forces qualification=null, so the verifier states its reason in text.
        reason=(verdict.get("qualification") or verdict.get("text") or "").strip() or "no reason given"
        return "UNSUPPORTED",reason,verdict
    if verdict["semantic_support"]=="PARTIALLY_SUPPORTED":
        return "PARTIALLY_SUPPORTED",(verdict.get("qualification") or "verifier: partially supported"),verdict
    return "SEMANTICALLY_SUPPORTED",None,verdict

def _eojeol_count(text:str)->int:
    return len([x for x in re.split(r"\s+",text.strip()) if x])

def _similarity(a:str,b:str)->float:
    a=" ".join(a.lower().split()); b=" ".join(b.lower().split())
    if not a or not b: return 0.0
    return difflib.SequenceMatcher(None,a,b).ratio()

def _latest_turn_by(session,agent_ids):
    wanted=set(agent_ids)
    for turn in reversed(session.turns):
        if turn.speaker_agent_id in wanted:
            return turn
    return None

def _latest_own_thesis(session,agent_id):
    for turn in reversed(session.turns):
        if turn.speaker_agent_id==agent_id and turn.thesis:
            return turn.thesis
    return None

def generate_debate_turn(adapter, agent, session, action: DebateAction, targets: list[str], verify: bool=True):
    opponent=_latest_turn_by(session,targets) or (session.turns[-1] if session.turns else None)
    opponent_text=opponent.text if opponent else None
    query=build_retrieval_query(session.topic,session.active_issue,opponent_text,action.value)
    evidence,trace=retrieve_own_evidence(agent,query)
    input_action=ACTION_MAP[action]
    if not evidence:
        return DebateTurn(
            turn_id=f"turn-{session.current_turn+1:03d}",speaker_agent_id=agent.paper_id,
            target_agent_ids=targets,action=action,
            text="현재 제 corpus 안에서는 이 논점에 충분한 근거가 없습니다.",
            support_ids=[],pages=[],evidence=[],semantic_support="UNSUPPORTED",
            context_turn_ids=[opponent.turn_id] if opponent else [],verification_status="ABSTAINED",
            thesis=None,target_claim=opponent_text,stance_update="NARROW",unresolved_point=session.active_issue or session.topic,
        ),trace

    target_lo,target_hi,accept_lo,accept_hi=LENGTH_POLICY[action]
    own_recent=[t.text for t in session.turns if t.speaker_agent_id==agent.paper_id][-3:]
    previous_thesis=_latest_own_thesis(session,agent.paper_id)
    payload={
        "agent_identity":{"paper_id":agent.paper_id,"author":agent.author,"title":agent.title,
                          "edition_id":agent.edition_id},
        "topic":session.topic,"active_issue":session.active_issue,
        "debate_action":action.value,"INPUT_ACTION":input_action,
        "opponent_context":None if opponent is None else {
            "turn_id":opponent.turn_id,"speaker_agent_id":opponent.speaker_agent_id,
            "text":opponent.text,"thesis":opponent.thesis},
        "previous_own_thesis":previous_thesis,
        "recent_own_turns":own_recent,
        "OWN_EVIDENCE":evidence,
        "length_guidance":{
            "unit":"Korean eojeol/space-separated words",
            "target_min":target_lo,"target_max":target_hi,
            "priority":"argument quality over filler; do not pad by repeating evidence"
        },
        "instruction":"Advance the argument under Debate Protocol V2. Lead with a clear thesis and directly engage the target claim."
    }
    allowed={e["statement_id"]:e for e in evidence}

    candidates=[]   # every parsed candidate, kept so a withheld turn can be audited

    def withheld(raw_turn):
        if not raw_turn: return None
        return {"text":raw_turn.get("text"),"thesis":raw_turn.get("thesis"),
                "statement_type":raw_turn.get("statement_type"),"support_ids":list(raw_turn.get("support_ids") or []),
                "pages":list(raw_turn.get("pages") or []),"self_reported_support":raw_turn.get("semantic_support")}

    opponent_ctx=None if opponent is None else {"turn_id":opponent.turn_id,"speaker_agent_id":opponent.speaker_agent_id,
                                                "text":opponent.text,"thesis":opponent.thesis}
    # Forbidden (out-of-period) terms the user or opponent introduced may be named in order to deny or
    # discuss them; the verifier still judges whether the turn attributes them to this paper.
    context_terms=" ".join(filter(None,[session.topic,session.active_issue,opponent_text]))

    def call_and_validate(call_payload):
        result=adapter.generate_typed_turn(system_contract=DEBATE_CONTRACT,payload=call_payload)
        raw=validate_typed_turn(json.loads(result.text))
        candidates.append(raw)
        if raw["action"]!=input_action:
            raise ValueError("model action mismatch")
        if raw["actor_paper"]!=agent.paper_id or raw["actor_edition_id"]!=agent.edition_id:
            raise ValueError("actor identity mismatch")
        if not set(raw["support_ids"])<=set(allowed):
            raise ValueError("support outside own evidence")
        pages=sorted({allowed[s]["page"] for s in raw["support_ids"]})
        if sorted(raw["pages"])!=pages:
            raise ValueError("page/support mismatch")
        if not _span_matches_evidence(raw.get("evidence_span"),[allowed[s] for s in raw["support_ids"]]):
            raise ValueError("evidence_span is not copied from the cited evidence")
        unreviewed={s for s in raw["support_ids"] if allowed[s].get("review_status")=="UNREVIEWED"}
        attributed={"AUTHOR_CLAIM","SOURCE_QUOTE"}
        if unreviewed and raw["statement_type"] in attributed:
            raise ValueError("unreviewed full-text passage cannot ground an AUTHOR_CLAIM or SOURCE_QUOTE")
        for claim in raw.get("claims") or []:
            if claim.get("statement_type") in attributed and set(claim.get("support_ids") or ())&unreviewed:
                raise ValueError("unreviewed full-text passage cannot ground an author-attributed claim")
        thesis=(raw.get("thesis") or "").strip()
        target_claim=(raw.get("target_claim") or "").strip()
        stance=raw.get("stance_update")
        if not thesis:
            raise ValueError("V2 thesis required")
        if action!=DebateAction.POSITION and opponent is not None and not target_claim:
            raise ValueError("V2 target_claim required")
        if stance not in {"MAINTAIN","REVISE","NARROW"}:
            raise ValueError("V2 stance_update required")
        count=_eojeol_count(raw["text"])
        if getattr(adapter,"provider","")!="fake":
            if count<accept_lo or count>accept_hi:
                raise ValueError(f"V2 length out of range: {count} words, accepted {accept_lo}-{accept_hi}")
            if any(_similarity(raw["text"],old)>=0.72 for old in own_recent):
                raise ValueError("V2 excessive repetition of own prior turn")
        agent.validate_output_text(raw["text"],context_text=context_terms,
                                   author_attributed=raw["statement_type"] in {"AUTHOR_CLAIM","SOURCE_QUOTE"})
        return raw,[allowed[s] for s in raw["support_ids"]],count

    try:
        raw,ev,word_count=call_and_validate(payload)
        trace={**trace,"grounding_retry_count":0,"v2_word_count":word_count}
    except Exception as first_exc:
        retry_payload={**payload,
            "STRICT_GROUNDING_RETRY":True,
            "allowed_support_ids":list(allowed),
            "instruction":(
                "Retry the same V2 debate turn. Correct the failure. Use ONLY allowed_support_ids. "
                "Keep pages exact. Provide thesis/target_claim/stance_update/unresolved_point. "
                f"Write within the accepted length range {accept_lo}-{accept_hi} words without padding or repetition. "
                "If evidence is limited, make the strongest defensible thesis first and then qualify it."
            )}
        try:
            raw,ev,word_count=call_and_validate(retry_payload)
            trace={**trace,"grounding_retry_count":1,"v2_word_count":word_count,
                   "first_grounding_error":f"{type(first_exc).__name__}: {first_exc}"}
        except Exception as exc:
            trace={**trace,"grounding_retry_count":1,
                   "first_grounding_error":f"{type(first_exc).__name__}: {first_exc}",
                   "generation_or_verification_error":f"{type(exc).__name__}: {exc}"}
            return DebateTurn(
                turn_id=f"turn-{session.current_turn+1:03d}",speaker_agent_id=agent.paper_id,
                target_agent_ids=targets,action=action,
                text="이 턴은 V2 논증·근거 검증을 통과하지 못해 발언을 보류합니다.",
                support_ids=[],pages=[],evidence=[],semantic_support="UNSUPPORTED",
                qualification=str(exc),context_turn_ids=[opponent.turn_id] if opponent else [],
                verification_status="REJECTED",thesis=None,target_claim=opponent_text,
                stance_update="NARROW",unresolved_point=session.active_issue or session.topic,
                verifier_note=f"structural check: {exc}",
                withheld_candidate=withheld(candidates[-1] if candidates else None),
            ),trace

    semantic_support=raw["semantic_support"]
    qualification=raw.get("qualification")
    verifier_note=None
    if verify:
        # The generator's own semantic_support is a self-assessment; publication
        # depends on a separate, history-free verifier call (fail closed).
        try:
            status,verifier_note,verdict=verify_turn_independently(adapter,agent,input_action,raw,ev,opponent_ctx)
        except Exception as exc:
            status,verifier_note,verdict="UNAVAILABLE",f"{type(exc).__name__}: {exc}",None
        trace={**trace,"independent_verification":{
            "status":status,"self_reported":raw["semantic_support"],"note":verifier_note}}
        if status in {"UNSUPPORTED","UNAVAILABLE"}:
            return DebateTurn(
                turn_id=f"turn-{session.current_turn+1:03d}",speaker_agent_id=agent.paper_id,
                target_agent_ids=targets,action=action,
                text="이 턴은 독립 근거 검증을 통과하지 못해 발언을 보류합니다.",
                support_ids=[],pages=[],evidence=[],semantic_support="UNSUPPORTED",
                qualification=("independent verifier: "+(verifier_note or status)),
                context_turn_ids=[opponent.turn_id] if opponent else [],verification_status="REJECTED",
                thesis=None,target_claim=opponent_text,stance_update="NARROW",
                unresolved_point=session.active_issue or session.topic,
                verifier_note=verifier_note or status,
                withheld_candidate=withheld(raw),
            ),trace
        semantic_support=status
        verification_status="PARTIAL" if status=="PARTIALLY_SUPPORTED" else "VERIFIED"
    else:
        trace={**trace,"independent_verification":{"status":"SKIPPED","self_reported":raw["semantic_support"]}}
        verification_status="UNVERIFIED"
        verifier_note="independent verification skipped; support is the generator's self-assessment ("+raw["semantic_support"]+")"

    return DebateTurn(
        turn_id=f"turn-{session.current_turn+1:03d}",speaker_agent_id=agent.paper_id,
        target_agent_ids=targets,action=action,text=raw["text"],
        support_ids=list(raw["support_ids"]),pages=list(raw["pages"]),evidence=ev,
        semantic_support=semantic_support,qualification=qualification,
        context_turn_ids=[opponent.turn_id] if opponent else [],verification_status=verification_status,
        thesis=raw.get("thesis"),target_claim=raw.get("target_claim"),
        stance_update=raw.get("stance_update"),unresolved_point=raw.get("unresolved_point"),
        verifier_note=verifier_note,
        unreviewed_support_ids=[s for s in raw["support_ids"] if allowed[s].get("review_status")=="UNREVIEWED"],
    ),trace
