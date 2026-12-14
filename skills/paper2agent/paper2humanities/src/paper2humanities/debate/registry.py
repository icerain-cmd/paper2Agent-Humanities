from __future__ import annotations
from pathlib import Path
from ..paper_agent import PaperAgent
from ..schema import ReviewStatus, StatementType

class AgentRegistry:
    def __init__(self, fixture_dir: str | Path, registered_dir: str | Path | None=None):
        self.fixture_dir=Path(fixture_dir)
        self.registered_dir=Path(registered_dir) if registered_dir else None
        self._agents: dict[str,PaperAgent]={}
        self._paths: dict[str,Path]={}
        self._origins: dict[str,str]={}
        self._rejected: list[dict[str,str]]=[]
        self.reload()

    def _candidate_paths(self):
        for path in sorted(self.fixture_dir.glob("*-agent.json")):
            if path.name.endswith("-phase2-agent.json"):
                continue
            yield path,"built_in"
        if self.registered_dir and self.registered_dir.exists():
            for path in sorted(self.registered_dir.glob("*/agent.json")):
                yield path,"registered"

    def reload(self):
        agents={}
        paths={}
        origins={}
        rejected=[]
        for path,origin in self._candidate_paths():
            try:
                agent=PaperAgent.from_json(path)
                if agent.paper_id in agents:
                    raise ValueError(f"duplicate paper_id in registry: {agent.paper_id}")
                agents[agent.paper_id]=agent
                paths[agent.paper_id]=path
                origins[agent.paper_id]=origin
            except Exception as exc:
                rejected.append({
                    "file":str(path.name if origin=="built_in" else path.parent.name),
                    "origin":origin,
                    "error":f"{type(exc).__name__}: {exc}",
                })
        self._agents=agents
        self._paths=paths
        self._origins=origins
        self._rejected=rejected
        return self

    def ids(self): return tuple(sorted(self._agents))

    def get(self, agent_id: str) -> PaperAgent:
        if agent_id not in self._agents:
            raise KeyError(f"unknown agent_id: {agent_id}")
        return self._agents[agent_id]

    def diagnostics(self):
        return {
            "loaded":len(self._agents),
            "registered":sum(x=="registered" for x in self._origins.values()),
            "built_in":sum(x=="built_in" for x in self._origins.values()),
            "rejected":list(self._rejected),
        }

    def describe(self):
        rows=[]
        for agent_id in sorted(self._agents):
            a=self._agents[agent_id]
            statements=list(a.store.values())
            grounded=[
                s for s in statements
                if s.statement_type in {StatementType.SOURCE_QUOTE,StatementType.AUTHOR_CLAIM}
            ]
            reviewed=[
                s for s in grounded
                if s.review_status==ReviewStatus.REVIEWED
            ]
            rows.append({
                "agent_id":a.paper_id,
                "display_name":f"{a.author} — {a.title}",
                "author":a.author,
                "title":a.title,
                "edition_id":a.edition_id,
                "concepts":list(a.concepts),
                "source_id":a.source_id,
                "statement_count":len(statements),
                "grounded_statement_count":len(grounded),
                "reviewed_grounded_count":len(reviewed),
                "source_file":self._paths[a.paper_id].name,
                "origin":self._origins[a.paper_id],
                "can_disable":self._origins[a.paper_id]=="registered",
                "full_text_pages":len(a.page_corpus.pages) if a.page_corpus else 0,
                "full_text_passages":len(a.page_corpus.passages) if a.page_corpus else 0,
                "full_text_problem":a.page_corpus_problem,
            })
        return rows
