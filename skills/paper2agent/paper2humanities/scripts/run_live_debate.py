#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys, shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from paper2humanities.debate import AgentRegistry, DebateEngine
from paper2humanities.runtime.model_adapter import CodexExecAdapter

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--agents", nargs="+", required=True)
    ap.add_argument("--topic", required=True)
    ap.add_argument("--turns", type=int, default=8)
    ap.add_argument("--model", default="gpt-6-sol")
    ap.add_argument("--json-out", type=Path)
    ap.add_argument("--no-verify", action="store_true",
                    help="skip the independent verifier call per turn (halves model calls; turns are then self-assessed only)")
    args=ap.parse_args()
    reg=AgentRegistry(ROOT/"fixtures")
    codex=shutil.which("codex") or str(Path.home()/".local/bin/codex")
    engine=DebateEngine(reg,CodexExecAdapter(model=args.model, executable=codex),verify=not args.no_verify)
    session=engine.create_session(args.agents,args.topic,args.turns)
    def show(turn,session):
        print(f"\n[{session.current_turn}/{session.max_turns}] {turn.speaker_agent_id} · {turn.action.value}")
        print(turn.text)
        if turn.support_ids:
            ev_by_id = {ev["statement_id"]: ev for ev in turn.evidence}
            def cite(sid):
                ev = ev_by_id.get(sid)
                if ev is None:
                    return f"{sid}@unresolved"
                printed = f"(printed p.{ev['printed_page']})" if ev.get("printed_page") else ""
                unreviewed = " [unreviewed passage]" if ev.get("review_status") == "UNREVIEWED" else ""
                return f"{sid}@p{ev['page']}{printed}{unreviewed}"
            citations = [cite(sid) for sid in turn.support_ids]
            print("  evidence:", ", ".join(citations))
            print(f"  verification: {turn.verification_status}")
            if turn.verifier_note:
                print(f"  verifier note: {turn.verifier_note}")
            if turn.qualification:
                print(f"  qualification: {turn.qualification}")
        else:
            print(f"  evidence: {turn.verification_status}" + (f" ({turn.qualification})" if turn.qualification else ""))
            if turn.withheld_candidate:
                print("  withheld candidate (not published):", (turn.withheld_candidate.get("text") or "")[:300])
    engine.run(session,on_turn=show)
    if args.json_out:
        args.json_out.write_text(json.dumps(session.to_dict(),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"\nSTATUS={session.status}; TURNS={len(session.turns)}")

if __name__=="__main__":
    main()
