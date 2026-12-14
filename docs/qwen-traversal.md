# Can Qwen use a recovered introduction?

This development experiment keeps the current Qwen 3.5 9B prompt and decoding fixed. It isolates a retrieval change after the [different reading instruction](connected-reading.md) failed. It excludes all official test agreements. No changes to the app or original records.

## Before scoring

Use all 17 claims on the same first eleven development agreements (187 per method). These were used for prior reader comparisons and are outside the 50 agreements used for [structural retrieval selection](scope-study.md). Do not treat them as an independent test. Run fresh SelfGraph ingestion and HydraDB queries in isolated namespaces. Require the same top twelve BGE seed IDs and 640-token cap as the published development dense reader. Disabled traversal must equal dense.

Compare dense with narrow traversal as primary and the [supplemental list policy](governing-clauses.md) as exploratory. For a given agreement and claim, share responses only when the serialized model requests match. Use previously recorded dense output first, then the previous graph output for a different matching request. Otherwise make one fresh local call per distinct request. Selection depends on request identity alone, never on whether a verdict was correct. Retain previous errors. Validate every new response with the existing verifier. Keep passage IDs in source order. Never supply edge names, retrieval ranks, annotations, example answers or previous responses to the model.

Count exact decisions, invalid outputs, macro F1, retrieval and citation recall, paired wins and losses, and how often Qwen actually cites a newly recovered evidence span. Use the published half-span rule. Bootstrap agreements with replacement 5,000 times using seed 42. The target requires at least 169/187. Keep all outcomes and distinguish fresh calls from cached predictions. Report no latency comparison. Skip promotion without a substantial gain, better citation recall, passing product regressions and independent confirmation.
