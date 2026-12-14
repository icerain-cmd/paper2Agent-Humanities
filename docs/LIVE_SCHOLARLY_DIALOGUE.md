# Live Scholarly Dialogue Runtime

Phase 3 has an experimental live path under `paper2humanities/runtime/`, separate from historical Phase-2 controlled fixtures.

Pipeline:

```
question -> query classification -> inspectable retrieval -> bounded evidence packet
         -> ModelAdapter -> typed turn -> provenance/publication checks -> semantic review
```

The runtime code contains no Phase-2 critique/response/synthesis wording. Historical controlled fixtures remain regression artifacts only.

## Model boundary

Generative execution uses a concrete Codex Exec adapter and a separate verifier model. The completed live Phase 3 dialogue and historical valid HOLDOUT30 V4 result are documented in `PHASE3_RESULTS.md`. A missing model runtime still produces an explicit `BLOCKED_NO_LIVE_MODEL_RUNTIME` outcome.

## Evidence packet

The generator receives only the research question, action, actor identity/edition, target, selected proposition IDs/evidence, dialogue history, and output contract. Gold answers and Phase-2 expected wording are not inputs.

## Retrieval

Phase 3 uses inverse-document-frequency scoring plus concept aliases and grounded-statement preference. The live panel classifies each raw query before retrieval. Retrieval respects action and edition, and returns an empty packet when no lexical or conceptual term overlaps; insufficient evidence requires abstention. Each turn saves candidate IDs/scores, selected evidence, and rejected candidates.

The known DEV50 is a development/regression set, not unseen generalization. Current page retrieval recall@6 over its 41 grounded queries is recorded in `evals/phase3/dev50-retrieval.json`.

## Abstention

The generation contract requires `UNRESOLVED` on insufficient evidence. Unsupported content must not be optimized into a rebuttal.

## Turn verification (debate runtime)

Every grounded debate turn now passes two checks before it is published:

1. **Evidence-span check** — the turn's `evidence_span` must be copied from the stored span of a statement it cites
   (whitespace-normalized; a contiguous excerpt of at least 8 characters is accepted). Otherwise the turn is retried once and then `REJECTED`.
2. **Independent verifier** — a second, history-free model call sees only the candidate turn and the evidence it cites
   and decides `SEMANTICALLY_SUPPORTED`, `PARTIALLY_SUPPORTED` (adds a qualification) or unsupported (`REJECTED`).
   The generator's own `semantic_support` is kept in the trace as `self_reported` but no longer decides publication.
   If the verifier call fails, the turn is `REJECTED` (fail closed).

Published turns carry `verification_status`:

| Status | Meaning |
|---|---|
| `VERIFIED` | independent verifier judged the turn fully supported |
| `PARTIAL` | supported only with the limits stated in `verifier_note` |
| `UNVERIFIED` | structural gates only; independent verification was switched off |
| `REJECTED` / `ABSTAINED` | withheld / insufficient evidence |
| `PASS` | legacy value in sessions recorded before this split |

`verifier_note` and `qualification` are shown in the web UI, the CLI and the Markdown/HTML/PDF exports.

This doubles model calls per turn. `run_live_debate.py --no-verify` (or `DebateEngine(..., verify=False)`) skips step 2;
turns are then self-assessed only and the trace records `independent_verification.status = SKIPPED`.

## Turn budget

Truncated plans keep the closing round: with `--turns N` the last turns (one per agent when `N >= 2 x agents`) are always `CLOSING`.
Previously the CLI default of 8 turns ended on `REVISION` with no closing statements.

## Retrieval for new papers

Korean tokens also index a particle-stripped stem (`집구시는`/`집구시의` → `집구시`). Concept aliases are per agent:
an agent JSON may declare `concept_aliases`; agents that do not declare it fall back to the legacy Benjamin/Lee table in
`fixtures/concept-aliases.json`. Agents built from PDF onboarding declare `{}` and do not inherit that table.

## Edition requests

Edition names are recognised with Korean particles attached (`V3에서`, `제3판의`, `3판`) and in German/English
(`dritte Fassung`, `second version`). A query naming only another edition returns `EDITION_MISMATCH`; a comparison that
names both editions (`제2판과 제3판의 …`) lets each edition agent answer from its own edition only.

## Auditing withheld turns (from the first live run)

- When the verifier rejects a turn, it states the reason in the abstention `text`, because the UNRESOLVED shape
  forces `qualification: null`. That reason is stored as `verifier_note`.
- A `REJECTED` turn keeps the withheld candidate (`withheld_candidate`: text, thesis, cited IDs, self-reported
  support) for audit. Exports and the UI show it in a collapsed block labelled *not published*. It is never used
  as the turn's text.
- The verifier receives the opponent turn being answered (`OPPONENT_CONTEXT`). Sentences that only report the
  opponent's position are checked against that turn for fairness and are not required to cite the speaker's
  evidence. The speaker's own claims still must be supported by the cited evidence.
- An out-of-period forbidden term (for example `기계세` for Lee 2019) may appear in a turn that is not author-attributed
  when the question or the opponent introduced the term, for example to say that the paper does not use it.
  Author-attributed turns and terms the agent introduces itself remain blocked.
