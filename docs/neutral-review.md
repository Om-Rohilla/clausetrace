# Rechecking inconclusive answers

This exploratory check uses the earlier 9B development records. It cannot alter the original benchmark, the separate eight-agreement training experiment, or the live app. We already know the errors in this development sample, so these results cannot estimate generalization.

## Decision before running

On the first three development agreements, keep the earlier 9B decisions and rerun **every** neutral result exactly once with a second instruction. Give it precisely the same passages, claim and 9B revision. No answer, gold label, span annotations, prompt history, graph metadata, file name or claim key goes to the model. Use the same validation and generation options. Require valid citations to issue any new affirmative or negative answer. Count an invalid recheck as an error. Use identical rules and alternate call order for both retrieval methods. Keep all 51 cases per method in the denominator.

Report corrected answers, regressions, exact accuracy, macro F1, citation recall, additional calls, model tokens and time. The saved first pass did not run again. Only new generation time is measured for the second pass. This check is separate from the main paired comparison and adds inference cost.

Continue to the earlier eight development agreements only if both methods match or improve their original accuracy and macro F1, with at least one net gain on each. This is a screening rule for further research. No promotion without a fresh independent evaluation.

## Reproduction

After setup and corpus download, use a local Ollama server with the same 9B digest as the earlier study. Run the following commands at the repository root. These make new local calls only for inconclusive results. Replace the example directory with the one printed by the first command.

```sh
.venv/bin/python -m benchmark.scope.recheck pilot
.venv/bin/python -m benchmark.scope.neutral_report runs/neutral-pilot-<id> --write
```

A first-pass provider failure is excluded from rechecking and still counts as an error. An output must name a supplied passage ID for a decisive answer. The verifier checks that the ID and text are real, without asserting that the interpretation is correct.
