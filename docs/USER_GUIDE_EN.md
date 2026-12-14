# Paper2Agent-Humanities User Manual

> **Status:** Experimental humanities extension. The Paper2Agent base is on `main`; evidence-bounded Paper2Humanities dialogue features are under development and review in Draft PRs (the runnable branch is currently `feat/full-text-retrieval`; see [INSTALL.md](INSTALL.md)). Always verify primary sources before citation or publication.

## 1. Purpose

Paper2Agent-Humanities is a research environment for turning papers into **source-bounded Paper Agents** and placing claims, concepts, and interpretations from different papers into structured scholarly dialogue.

The humanities layer distinguishes:

- `SOURCE_QUOTE`: direct source text
- `AUTHOR_CLAIM`: a claim demonstrably attributable to the author
- `INTERPRETATION`: scholarly interpretation
- `AI_SYNTHESIS`: AI-generated synthesis across evidence
- `CRITIQUE`: criticism
- `UNRESOLVED`: insufficient, conflicting, or open evidence

The governing principle: **preserve who actually said what, in which source, before optimizing for fluent AI output.**

## 2. Getting started

### Requirements
Git, Python 3.10 or newer, the Codex CLI logged in with a ChatGPT account, and the paper PDF or authoritative source. The Paper2Skill step also needs a skill/shell-capable coding agent such as Claude Code or Codex. Package installation and a quick check are in [INSTALL.md](INSTALL.md).

```bash
git clone https://github.com/icerain-cmd/paper2Agent-Humanities.git
cd paper2Agent-Humanities
```

For stable upstream functionality, follow the root `README.md` and `skills/paper2agent/SKILL.md`. For the experimental Paper2Humanities features, follow section 7.

### Recommended sequence

1. Acquire the authoritative source.
2. Use **Paper2Skill first** for ingestion, page review, and source-hash verification.
3. Build a Paper Agent from the reviewed source bundle.
4. Type propositions with the six categories above.
5. Validate page evidence for every `SOURCE_QUOTE` and `AUTHOR_CLAIM`.
6. Keep **one Paper Agent per paper/source** in multi-paper research.
7. Run critique and response, then re-check primary evidence.
8. Treat synthesis and research questions as AI outputs requiring human judgment.

## 3. Non-negotiable boundaries

### One agent, one bounded corpus
A Paper Agent should represent an author only through evidence in its assigned paper. Do not silently inject other papers, later writings, web knowledge, or general model knowledge.

### Keep editions separate
Different editions should remain separate sources when differences matter. The Benjamin experiments in this project keep V2 and V3 as independent Paper Agent sources.

### Separate author claims from interpretation
- “The author argues X.” → `AUTHOR_CLAIM`; source evidence required.
- “This passage can be interpreted as X.” → `INTERPRETATION`.
- “Reading A and B together suggests C.” → `AI_SYNTHESIS`.

A compelling AI interpretation does not become an author claim.

### Allow the system to stop
When evidence is insufficient or conflicting, preserve `UNRESOLVED`. Filling gaps with plausible prose is not scholarship.

## 4. Core research workflows

### A. Deep-read one paper
Ask for central propositions with pages, direct evidence, concepts in context, premises and conclusions, what the paper does **not** explicitly claim, and passages requiring interpretation. The goal is an **argument map**, not merely a summary.

### B. Compare two papers
Start with one shared research question. Require each agent to answer from its own source. Preserve provenance when identifying similarities, differences, and conceptual asymmetries.

### C. Scholarly debate
Recommended sequence:

1. **POSITION** — source-grounded position
2. **CRITIQUE** — assumptions, gaps, or tensions
3. **REBUTTAL** — response within the agent's own evidence
4. **REVISION** — what can change and what remains
5. **CLOSING** — agreements, disagreements, new research questions

For research, prefer “According to evidence in this edition...” over unconstrained role-play such as “Benjamin would say...”.

### D. Debate with 2–3 papers
Keep discussion issue-centered and preserve source identity for each substantive turn. The synthesis agent is **not a judge**. Ask it for shared problems, unresolved differences, gaps between literatures, claims needing verification, and follow-up research questions.

## 5. A practical guide for humanities scholars

### 1) Let another theory attack your own paper
Turn your paper into an agent and expose it to critique from a classical or competing theoretical paper. This can reveal assumptions and conceptual leaps hidden by familiarity.

### 2) Ask “Where do they diverge?” before “Who is right?”
The precise point at which concepts diverge may be more valuable than an artificial winner.

### 3) Capture moments of Artura
When an unexpected connection or momentary insight emerges, do not immediately promote it to a conclusion. Save it as a research memo.

Record:
- which statements or concepts triggered it,
- which sources were involved,
- whether AI proposed the connection or the researcher recognized it,
- whether primary-source evidence can support it,
- what additional literature is needed.

**The generation of insight and the validation of insight are different stages.**

### 4) Preserve disagreement deliberately
Do not force incompatible theories into consensus. An `UNRESOLVED` disagreement can be more productive than synthetic harmony.

### 5) Use the system to generate questions
Ask: What remains unanswered by both texts? Which concept is shared but differently defined? Does one theory expose a blind spot in the other? Do edition or historical changes alter the argument?

### 6) Treat AI as a research environment, not an author simulator
A Paper Agent does not reproduce an author's consciousness or intention. It is a **research interface that generates bounded utterances from reviewed textual evidence**.

## 6. Pre-research checklist

- [ ] Do quotations and page numbers match the primary source?
- [ ] Has an interpretation been mislabeled as `AUTHOR_CLAIM`?
- [ ] Have different editions been mixed?
- [ ] Has another paper's claim been attributed to the wrong author?
- [ ] Is AI synthesis being mistaken for scholarly consensus?
- [ ] Is each rebuttal supported by the responding paper?
- [ ] Is insufficient evidence preserved as `UNRESOLVED`?
- [ ] Have novelty and prior literature for new questions been checked separately?
- [ ] Has the researcher reviewed the final interpretation and judgment?


## 7. Hands-on: run a real Live Debate

The debate runner, web UI, independent verification and whole-paper search currently live on the **`feat/full-text-retrieval`** branch (Draft PRs #7 and #8), not on `main`. Follow [INSTALL.md](INSTALL.md) to install. The steps below assume it is done.

### 7.1 Prepare the experimental branch

```bash
git clone https://github.com/icerain-cmd/paper2Agent-Humanities.git
cd paper2Agent-Humanities
git switch feat/full-text-retrieval
pip install -r skills/paper2agent/paper2humanities/requirements.txt
codex login
```

You need the Codex CLI, logged in with your own ChatGPT account. Every model call uses that account's quota.

### 7.2 Included agents

| Agent ID | Source |
|---|---|
| `benjamin-artwork-v2` | Benjamin, "The Work of Art in the Age of Its Technological Reproducibility", second version |
| `benjamin-artwork-v3` | The same essay, third version |
| `lee-aura-2019` | Lee Yongwook (2019), on the direction of aura research in the age of technical editing (in Korean) |

The fixtures are in `skills/paper2agent/paper2humanities/fixtures/`. Three files there are supporting data and are not registered as debate agents: `concept-aliases.json` (a concept synonym table), `lee-aura-2019-evidence-index.json` and `lee-aura-2019-phase2-agent.json`.

Benjamin V2 and V3 remain separate agents because edition identity is part of the evidence boundary:
- If a question names only another edition ("in the third version…"), the agent answers `EDITION_MISMATCH` instead of answering.
- If a question compares two editions ("the second and third versions…"), each edition agent answers from its own edition only.

### 7.3 Run a Benjamin–Lee debate

From the repository root:

```bash
python skills/paper2agent/paper2humanities/scripts/run_live_debate.py \
  --agents benjamin-artwork-v2 lee-aura-2019 \
  --topic "How should technical reproduction and the transformation of aura be understood?" \
  --turns 6 \
  --json-out debate-result.json
```

- `--turns` is the **total number of turns in the session**, not the number per agent. The last turns are reserved for CLOSING, so even a short debate ends with closing statements. The default is 8.
- `--model` defaults to `gpt-6-sol`. You can pass any other model ID your account can use.
- Each turn makes one call to generate it and one independent verification call. `--no-verify` switches verification off. The turn then carries only the model's self-assessment, so this is not recommended for research.

### 7.4 Reading the result

For each turn the terminal shows the agent, the action type, the text, the evidence and the verification result:

```text
[3/6] lee-aura-2019 · CRITIQUE
...turn text...
  evidence: LEE-S03@p5(printed p.112), lee-aura-2019-P0021@p7(printed p.114) [unreviewed passage]
  verification: PARTIAL
  verifier note: ...
```

**Verification status.** A separate verification call judges each turn. It sees only the turn and its evidence, not the debate history.

| Status | Meaning | What to do |
|---|---|---|
| `VERIFIED` | The cited evidence directly supports the turn | Still check the source page |
| `PARTIAL` | Only part is supported; a qualification is attached | Read the qualification and separate what the evidence does not reach |
| `UNVERIFIED` | Not contradicted, but not confirmed either | Treat it as a hypothesis |
| `REJECTED` | The evidence does not support the turn, so it is **withheld** | Read the withheld candidate (below) |
| `ABSTAINED` | The agent declined to speak for lack of evidence | Normal behaviour; narrow the question or add sources |

**Withheld candidates.** A turn that fails verification shows a notice that it is withheld (in Korean: "발언을 보류합니다") in place of its text. The original candidate and the verifier's reason (`verifier note`) are still kept in the JSON record and in exports. Reading why a turn failed is useful in itself: it marks weak evidence, or a place where the agent tried to speak beyond its own source.

**Unreviewed source passages.** Evidence marked `[unreviewed passage]` comes from the full text of the source (section 7.6), not from a statement a researcher approved.
- Such evidence can ground only `INTERPRETATION`.
- It can never ground `AUTHOR_CLAIM` or `SOURCE_QUOTE`.

`printed p.` is the journal's printed page; `p` is the PDF page number. Confirm the printed page in the source before citing it.

### 7.5 Save a research memo

Treat the JSON written with `--json-out` as the session record. Preserve it, and keep a separate memo:

```text
Research question:
Agents / editions:
Branch or commit / model:
Debate session file:
Core conflict:
Strongest objection:
Withheld candidates and the verifier's reasons:
Revision needed in my paper:
Artura candidate:
Source passages to re-check:
Additional literature:
Final researcher judgment:
```

Keep **Artura candidates** apart from the debate's conclusions. A sudden insight is the start of a hypothesis, not verified knowledge.

### 7.6 Turn on whole-paper search (optional)

By default, agents cite only approved statements. On the Lee 2019 test set:
- 22 of the 41 questions target pages that have no approved statement.
- Across all 41 questions, statements alone brought back the right page 37% of the time.
- Adding a page-level index of the source PDF raised this to 93%.

```bash
python skills/paper2agent/paper2humanities/scripts/build_page_corpus.py \
  --agent skills/paper2agent/paper2humanities/fixtures/lee-aura-2019-agent.json \
  --pdf /path/to/source.pdf --out-dir ~/p2h-corpus
export P2H_PAGE_CORPUS_DIR=~/p2h-corpus
```

- The PDF's hash must match the source recorded in the agent. Other editions and re-exported PDFs are rejected.
- The sample agents carry no source text, for copyright reasons, so you need your own copy of the source PDF.
- The generated `*.pages.json` files contain the source text. Do not share or commit them.

See [FULL_TEXT_RETRIEVAL.md](FULL_TEXT_RETRIEVAL.md) for details.

### 7.7 Web interface

```bash
python skills/paper2agent/paper2humanities/scripts/serve_debate_api.py --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765/debate`. From there you can:
- choose agents and run debates;
- intervene mid-debate and resume interrupted sessions;
- export to Markdown, JSON or PDF;
- register new agents.

Exports include the verification status, verifier notes, withheld candidates, printed pages and unreviewed-passage marks.

Sessions are stored in `P2H_DATA_DIR`. The default is `agent_store/` inside the skill folder; a path outside the repository is safer.

To let others connect:
- set `P2H_AUTH_USER` and `P2H_AUTH_PASSWORD`;
- put the server behind TLS.

Their debates also run on the server owner's Codex account.

## 8. Adding your own paper

Keep clear **what is automated and what still falls to the researcher**.

The web UI has a draft workflow under **새 Scholarly Agent 등록** (register a new scholarly agent) → **논문 PDF** (paper PDF). The UI labels are in Korean. What it produces is a **draft for review**, not a verified agent.

### 8.1 Draft an agent from a PDF in the web UI

1. **PDF**: upload a PDF with a text layer (up to 25 MB). Scanned PDFs are stopped by the quality check.
2. **Extract**: check the per-page text extraction quality.
3. **Metadata**: confirm or correct the title, author, Paper ID (`author-year-short-title`), year, journal and DOI.
4. **Statements**: Codex drafts statement candidates. Check each one's type and page, then approve or discard it.
   - The **고신뢰 Author Claim 승인** button approves every `AUTHOR_CLAIM` candidate with confidence of 0.9 or more in one step.
   - It is a convenience only. Check the approved candidates against the source afterwards.
5. **Build → Register**: build the agent from the approved candidates and register it. Agents built this way include the whole-paper search index automatically.

**Caution.** The candidates in step 4 are written by the model. They can contain wording that is not in the source or wrong pages. Approval is the researcher's judgment, made after reading the source.

### 8.2 Verifying with Paper2Skill first

When page accuracy matters especially, or the PDF quality is poor, run Paper2Skill's source verification first instead of the web flow. You can ask a coding agent:

```text
Process this paper with Paper2Skill.
Preserve page review and the source hash, and prepare a reviewed source bundle
for a humanities Paper Agent. Separate author claims from interpretation, and
do not invent pages or claims that cannot be verified.

Paper: <PDF or accessible source>
Working folder: <PROJECT_DIR>
```

Register the resulting agent JSON in the web UI's **Agent JSON** tab.

### 8.3 Minimum requirements for a new Paper Agent

Before a new agent enters a debate, it needs at least:

- a unique `paper_id / agent_id`;
- exact author, title and edition information, and the source SHA-256;
- a reviewed evidence index;
- supporting statement IDs;
- real page information;
- separation of `AUTHOR_CLAIM` from `INTERPRETATION`;
- an explicit corpus boundary.

Apply the same standard even when you are the author of the paper.

### 8.4 Validate alone before debate

Do not start a multi-agent debate right away. First question the new agent about its own paper:

1. State three core propositions with their supporting pages.
2. Name three things the paper does not explicitly claim.
3. Separate sentences that need interpretation from the author's direct claims.
4. For questions without evidence, do not answer: mark them `UNRESOLVED` or abstain.

Also ask a few questions that contain a deliberately false premise. The agent should reject or correct the premise, or withhold its answer. If it produces false author attributions or invented pages at this stage, keep it out of debates.

### 8.5 Start with two agents, then expand to three

Start with **two agents and one clearly defined issue**. Add a third paper once the debate is stable.

Good topics:
- Where exactly do the two papers' core concepts diverge?
- What does A's theory explain that B's cannot?
- If B's critique is accepted, which of A's propositions must change?

Poor topics:
- Who is greater?
- How would these two judge today's AI?
- Debate freely.

The poor topics invite role-play and the model's general knowledge rather than the sources.

## 9. Turning debate into scholarship

Live Debate is not itself a research result. Use three stages:

**Discovery → Verification → Researcher judgment**

### Discovery
Find unexpected connections, objections, and Artura candidates in the friction between agents.

### Verification
Return to the evidence IDs and primary-source pages. Add relevant secondary literature when needed.

### Researcher judgment
Decide whether the connection is merely verbal similarity or a defensible conceptual relation. In publication, do not cite AI debate as scholarly authority; rebuild the argument from primary sources, prior scholarship, and your own reasoning.

Used this way, Paper2Agent-Humanities is not an “AI that writes the paper for you.” It is **a research environment in which scholars design friction between texts and discover new questions**.

## 10. Implementation status and citation

Paper2Humanities is being developed as a sidecar extension rather than a rewrite of the upstream core. The public `main` remains close to upstream Paper2Agent, while Humanities functionality is layered through Draft PRs (as of December 2026, `feat/full-text-retrieval`).

What has been checked with a real model, and the limits:

- On 9 questions with a false premise, the agents rejected the premise in all 9. Five answers were published (3 VERIFIED, 2 PARTIAL) and four were withheld.
- In a 6-turn debate test, the two POSITION turns passed as PARTIAL. All four CRITIQUE and CLOSING turns were withheld by the independent verifier, although the model had rated them as supported.
  - The main cause: the verifier could not see the opponent's turn, so even sentences summarising the opponent's position were judged unsupported.
  - This was fixed afterwards, together with a problem from the false-premise test: denials tripped the forbidden-term check.
  - The fixes have **not been re-tested with a real model.** Critique and closing turns may still be withheld often.
- Withholding is not a failure; it is the evidence boundary at work. If it shortens your debates, narrow the issue or turn on whole-paper search (7.6).

When using the project in research, cite the original Paper2Agent/Nature work as appropriate. When reporting use of this Humanities fork, record the commit/branch, source editions, models, whether verification was on (`--no-verify`), whether whole-paper search was used, prompts/protocol, and human-review procedure.

**AI-generated dialogue does not replace the source. The primary text remains the final evidentiary authority.**
