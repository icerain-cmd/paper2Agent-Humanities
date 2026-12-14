#!/usr/bin/env python3
"""Page recall of approved-statement retrieval vs. statements + full-text passages.

Needs the agent's page corpus (P2H_PAGE_CORPUS_DIR or --corpus-dir). Reports only numbers
and IDs, never source text, so the output can be committed for private sources.
"""
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--panel",default=str(ROOT/"evals"/"lee-aura-2019-adversarial-panel.json"))
    ap.add_argument("--agent",default=str(ROOT/"fixtures"/"lee-aura-2019-agent.json"))
    ap.add_argument("--corpus-dir")
    ap.add_argument("--output")
    args=ap.parse_args()
    if args.corpus_dir: os.environ["P2H_PAGE_CORPUS_DIR"]=args.corpus_dir
    from paper2humanities import PaperAgent
    from paper2humanities.runtime.retrieval import retrieve, retrieve_passages
    from paper2humanities.debate.evidence import retrieve_own_evidence
    agent=PaperAgent.from_json(args.agent)
    if agent.page_corpus is None:
        sys.exit(f"no page corpus loaded: {agent.page_corpus_problem or 'set P2H_PAGE_CORPUS_DIR'}")
    panel=json.loads(Path(args.panel).read_text(encoding="utf-8"))
    rows=[r for r in panel["records"] if r.get("expected_page") is not None]
    statement_pages={s.page for s in agent.store.values() if s.page}
    def recall(pages_lists,k): return sum(r["expected_page"] in p[:k] for r,p in zip(rows,pages_lists))/len(rows)
    stmt=[[h.page for h in retrieve(agent,r["query"],limit=12)[0]] for r in rows]
    pas=[[h.pdf_page for h in retrieve_passages(agent,r["query"],limit=12)[0]] for r in rows]
    merged=[[e["page"] for e in retrieve_own_evidence(agent,r["query"])[0]] for r in rows]   # runtime default 6+4
    merged_eq=[[e["page"] for e in retrieve_own_evidence(agent,r["query"],limit=3,passage_limit=3)[0]] for r in rows]
    uncovered=[r for r in rows if r["expected_page"] not in statement_pages]
    per=[{"query_id":r["query_id"],"expected_page":r["expected_page"],
          "page_has_approved_statement":r["expected_page"] in statement_pages,
          "statements_top6":s[:6],"passages_top6":p[:6],"runtime_evidence_pages":m}
         for r,s,p,m in zip(rows,stmt,pas,merged)]
    report={
      "scope":"FULL_TEXT_RETRIEVAL_PAGE_RECALL","panel":Path(args.panel).name,"agent":agent.paper_id,
      "grounded_queries":len(rows),"approved_statements":len(list(agent.store.values())),
      "pages_with_approved_statement":len(statement_pages),"full_text_pages":len(agent.page_corpus.pages),
      "full_text_passages":len(agent.page_corpus.passages),
      "queries_whose_page_has_no_approved_statement":len(uncovered),
      "statements_only":{"R@1":recall(stmt,1),"R@3":recall(stmt,3),"R@6":recall(stmt,6)},
      "passages_only":{"R@1":recall(pas,1),"R@3":recall(pas,3),"R@6":recall(pas,6)},
      "runtime_evidence_6_statements_plus_4_passages":{"page_in_evidence":recall(merged,10)},
      "equal_budget_3_statements_plus_3_passages":{"page_in_evidence":recall(merged_eq,6)},
      "per_query":per,
    }
    out=json.dumps(report,ensure_ascii=False,indent=2)
    if args.output: Path(args.output).write_text(out+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="per_query"},ensure_ascii=False,indent=1))

if __name__=="__main__":
    main()
