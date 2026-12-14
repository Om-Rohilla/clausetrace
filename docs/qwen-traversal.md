# Can Qwen use a recovered introduction?

This development experiment keeps the current Qwen 3.5 9B prompt and decoding fixed. It isolates a retrieval change after the [different reading instruction](connected-reading.md) failed. It excludes all official test agreements. No changes to the app or original records.

## Before scoring

Use all 17 claims on the same first eleven development agreements (187 per method). These were used for prior reader comparisons and are outside the 50 agreements used for [structural retrieval selection](scope-study.md). Do not treat them as an independent test. Run fresh SelfGraph ingestion and HydraDB queries in isolated namespaces. Require the same top twelve BGE seed IDs and 640-token cap as the published development dense reader. Disabled traversal must equal dense.

Compare dense with narrow traversal as primary and the [supplemental list policy](governing-clauses.md) as exploratory. For a given agreement and claim, share responses only when the serialized model requests match. Use previously recorded dense output first, then the previous graph output for a different matching request. Otherwise make one fresh local call per distinct request. Selection depends on request identity alone, never on whether a verdict was correct. Retain previous errors. Validate every new response with the existing verifier. Keep passage IDs in source order. Never supply edge names, retrieval ranks, annotations, example answers or previous responses to the model.

Count exact decisions, invalid outputs, macro F1, retrieval and citation recall, paired wins and losses, and how often Qwen actually cites a newly recovered evidence span. Use the published half-span rule. Bootstrap agreements with replacement 5,000 times using seed 42. The target requires at least 169/187. Keep all outcomes and distinguish fresh calls from cached predictions. Report no latency comparison. Skip promotion without a substantial gain, better citation recall, passing product regressions and independent confirmation.

## Reproduction

Use the repository setup and `make corpus`. For a fresh run, start HydraDB with `make db` and the verified Qwen service described in the README. Use a fresh directory. The first command can resume a stopped run with its existing directory. The scorer rejects missing, duplicate and inconsistent requests.

```sh
.venv/bin/python -m experiments.traversal runs/qwen-traversal
.venv/bin/python -m experiments.traversal_score runs/qwen-traversal write
```

The retrieval ledger stores ranks, token counts and actual one-hop edges returned by the database, including offsets and extraction method. Each temporary agreement namespace is removed in a finally block. The scorer reconstructs requests from the verified development corpus and selected IDs, hashes the serialized payloads, validates returned citations against the source, and joins annotations only after the decisions are fixed. No model sees cached answers. The annotated span threshold is 50% character coverage as in the original evaluation.

Fresh model calls are incremental compute only. The two policies can share a new request, so their fresh counts do not add to the number of new calls. Reuse avoids variation on identical inputs. Calls made on different occasions can still differ in spite of temperature zero. Local API cost is zero. Electricity and machine time are unpriced.
