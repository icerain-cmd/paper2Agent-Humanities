#!/usr/bin/env python3
"""Build a full-text page corpus for an existing agent from its source PDF.

The PDF must hash to the agent's source.sha256. The output contains the paper's text:
keep it out of the repository for private or copyrighted sources, and point the runtime
at it with P2H_PAGE_CORPUS_DIR (file name <paper_id>.pages.json) or the agent's
page_corpus_file field.

  python scripts/build_page_corpus.py --agent fixtures/lee-aura-2019-agent.json \
      --pdf /path/to/source.pdf --out-dir ~/p2h-corpus
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from paper2humanities.page_corpus import build_corpus_from_pdf

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent",type=Path,required=True)
    ap.add_argument("--pdf",type=Path,required=True)
    ap.add_argument("--out-dir",type=Path,required=True)
    args=ap.parse_args()
    data=json.loads(args.agent.read_text(encoding="utf-8"))
    corpus=build_corpus_from_pdf(args.pdf,data["paper_id"],data["source"]["sha256"])
    args.out_dir.mkdir(parents=True,exist_ok=True)
    out=args.out_dir/f"{data['paper_id']}.pages.json"
    out.write_text(json.dumps(corpus.to_dict(),ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
    printed=[p["printed_page"] for p in corpus.pages if p["printed_page"]]
    print(json.dumps({"out":str(out),"pages":len(corpus.pages),"passages":len(corpus.passages),
                      "printed_pages":f"{printed[0]}-{printed[-1]}" if printed else None},ensure_ascii=False))

if __name__=="__main__":
    main()
