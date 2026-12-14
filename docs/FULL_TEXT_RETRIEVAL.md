# Whole-paper search (full-text page corpus)

## Why

A Paper Agent used to search only its researcher-approved statements. The Lee 2019 agent has
12 statements on 10 of the paper's 31 pages. In the frozen 41-query Lee panel, 22 queries ask about a
page with no approved statement. No ranking change can find those pages.

## Design

- **Two evidence tiers.** Approved statements (`review_status: REVIEWED`) remain primary and are
  retrieved first. Then the paper's own full text is searched as **unreviewed passages**: windows
  of three sentences, stride two, that never cross a page boundary.
- **Attribution guard.** Passages have `statement_type: UNREVIEWED_PASSAGE`,
  `evidence_voice: UNKNOWN`, `review_status: UNREVIEWED`. A passage may be the author's own voice or
  a quotation of someone else, and nobody has checked which. The runtime therefore rejects any
  turn or claim typed `AUTHOR_CLAIM` or `SOURCE_QUOTE` that rests on a passage. Passages may support
  interpretation, critique and synthesis.
- **Provenance in every output.** Turns record `unreviewed_support_ids`. The web UI, the CLI and
  the Markdown/HTML/PDF exports label such evidence as *unreviewed full-text passage*.
- **Printed pages.** Printed page numbers are detected from running headers and footers. A common
  offset must hold on at least half of the pages. Citations then read `p.24 (printed p.270)`.
- **Bound to the source.** A corpus loads only when its `source_sha256` equals the agent's source
  hash. A mismatched corpus is ignored and reported in `GET /api/debate/agents` as
  `full_text_problem`. `build_page_corpus.py` refuses a PDF whose hash differs. For example, a
  re-exported HWP PDF of the same article is a different source.
- **Editions.** Passage search applies the same edition-request rule as statement search.

## Where the text lives

| Agent origin | Page corpus |
|---|---|
| PDF onboarding (`/api/agents/from-pdf/...`) | embedded in the stored `agent.json` (`page_corpus`) |
| Built-in fixtures | not committed (private/copyrighted sources). Build it locally and set `P2H_PAGE_CORPUS_DIR` |
| Any agent JSON | `page_corpus_file` relative to the agent file |

```bash
python skills/paper2agent/paper2humanities/scripts/build_page_corpus.py \
  --agent skills/paper2agent/paper2humanities/fixtures/lee-aura-2019-agent.json \
  --pdf /path/to/source.pdf --out-dir ~/p2h-corpus
export P2H_PAGE_CORPUS_DIR=~/p2h-corpus
```

`*.pages.json` is git-ignored. Without a corpus an agent behaves exactly as before.

## Measured effect (Lee 2019, frozen 41-query panel)

Run with `scripts/evaluate_full_text_retrieval.py`. The output has page numbers and IDs only:
`evals/full_text/lee-aura-2019-full-text-retrieval.json`.

| Retrieval | Page recall |
|---|---:|
| approved statements only, top 6 | 0.366 |
| full-text passages only, top 1 / 3 / 6 | 0.561 / 0.780 / 0.854 |
| runtime evidence: 6 statements + 4 passages | **0.927** |
| equal budget: 3 statements + 3 passages | 0.902 |

The three remaining misses are adversarial items: one false attribution, one concept neighbour and
one mixed-voice item.

Limits:
- The panel is a development panel, not a holdout, and has a single paper.
- The panel queries were written with the pages in view, which favours lexical retrieval.
- More evidence also means more material for questions with a false premise. Whether the generator
  and the verifier still abstain on those questions needs a live-model run.
