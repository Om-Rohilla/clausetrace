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

## Pilot

On the first three development agreements, the extra pass corrected two of the 19 dense rechecks and one of the 18 graph rechecks, with no regressions or invalid outputs. Both methods then scored 43/51 (84.31%), macro F1 .7295 and citation recall 61.06%. Both passed the screening rule. The two methods started with different numbers of neutral predictions, so this policy does not spend exactly the same number of calls per arm. This is a conditional workflow study, excluded from the official comparison.

[All 37 rechecks, input IDs and incremental costs](../benchmark/scope/records/neutral-pilot). To reproduce the second group, substitute `confirmation` for `pilot` in the commands above.

## Recovery

Two workspace renames interrupted the second group while Python was constructing a local HTTP client. No model request had been sent for the next row in either interruption. The saved prefixes held 121 and 130 decisions. The resume tool checks the manifest, source hashes, original parent runs, claim order, retrieval arms and input IDs before appending only missing calls. It retains recorded errors. To continue a partial run once its writer has stopped, use `.venv/bin/python -m benchmark.scope.resume runs/neutral-confirmation-<id>`. A complete ledger cannot be resumed.

The SHA-256 hashes of the first 121 and 130 lines, including newlines, were `bff56389a48ae07f30007b77db8e8a68323e65ee8912c96c237f78b322911810` and `270e872a9508f0b63dc5c60afe6ab55c531ebb67d96d578de84d58e0461b6088`. The interruptions add wall-clock time outside the recorded calls.

## Follow-up decision

**Reject automatic rechecking.** The second pass made more mistakes than it fixed on the earlier eight development documents. Each method finished at 103/136 (75.74%). The improvement on the pilot did not carry over. The current live reader remains in place.

| Measure | Dense | Graph |
|---|---:|---:|
| First-pass answers correct | 105 | 106 |
| Extra calls | 86 | 89 |
| Corrected / newly wrong | 3 / 5 | 2 / 5 |
| Final macro F1 | .6531 | .6360 |
| Final citation recall | 60.32% | 60.05% |
| Extra input / output tokens | 75,319 / 1,884 | 77,752 / 1,953 |
| Total additional generation and validation time | 322.66 s | 312.42 s |

All 175 second-pass outputs passed validation. The original party-ambiguity rejection in each arm still counts as incorrect. More of the annotated evidence was cited, but the rechecks were less accurate overall. The additional local calls incurred no API fees. Compute and energy remain unpriced.

[Complete recheck ledger and confusion matrices](../benchmark/scope/records/neutral-confirmation) · [Original development records](../benchmark/readers/qwen-confirmation). Run `make scope-report` after setup and corpus download for a read-only replay of both groups.
