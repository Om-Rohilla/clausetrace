# Development study of stronger local readers

The released test run stays frozen. This separate experiment is confined to ContractNLI development agreements. Its sole purpose is to decide whether a second reader is worth using for review. It cannot replace the [official test result](../benchmark/REPORT.md).

## Decision before scoring

1. Use documents 3, 7 and 9 in development release order for a pilot. Compare the existing [Qwen 2.5 3B development records](../benchmark/results/dev) to Gemma 3 4B and Qwen 3.5 9B with a shared revised instruction. The candidates see the statement before and after the excerpts, and the schema asks for evidence before a decision. This compares model and prompt packages. It cannot isolate model size.
2. Select the challenger with higher graph accuracy on the pilot. Break a tie by graph macro F1, then by citation recall. If neither matches the original, report that result and keep the original. No tuning or replacing documents in the confirmation group.
3. For confirmation use the next eight complete development agreements in order (10, 12, 13, 14, 15, 16, 17, 19). Evaluate all 17 hypotheses in each. Run the original reader and selected challenger separately. Report both retrieval methods, errors, citations, latency and paired outcomes even if dense wins. A model upgrade and a graph improvement are different claims.
4. Require improved graph classification accuracy and macro F1 on confirmation before offering the candidate. Check it separately at the interactive three-passage limit on fictional cases, especially exceptions, missing evidence and changes to the responsible party. Keep the released comparison accessible even if the app offers another reader.

Each comparison uses identical BGE seeds, original wording, document ordering, 12 passages maximum and 640 passage tokens per arm. Only graph retrieval consults stored HydraDB links. The model sees text and neutral passage IDs. Neither the request nor the extractor receives annotations. The reader validates returned IDs and text offsets. Invalid outputs count as incorrect. Generation is serial with alternating arm order, temperature zero and no retries. The development pilot and confirmation are small, nonrandom, related samples. An independent future test is needed to establish generalization. No assumption of 90% accuracy.

## Reproduce the development work

Use the root README setup, review provider terms and run `make corpus` and `make db`. Start Ollama. These commands generate new local predictions and require enough memory and disk for the weights. The original reader is installed by setup.

```sh
ollama pull gemma3:4b
ollama pull qwen3.5:9b
.venv/bin/python -m benchmark.challenge gemma pilot
.venv/bin/python -m benchmark.challenge qwen pilot
.venv/bin/python -m benchmark.challenge original confirmation
# Qwen was selected on the pilot.
.venv/bin/python -m benchmark.challenge qwen confirmation
```

Each run writes a new manifest, per-document overhead, predictions and the original scorer's output under runs/reader-*. Confirm the digest in the manifest because Ollama tags can change. The warm-up call is separate from the timed responses. Inference is local with no model API charge. Electricity and hardware are unpriced.

## Audit and interactive checks

```sh
.venv/bin/python -m benchmark.reader_audit benchmark/results/dev <candidate-pilot-directory>
.venv/bin/python -m benchmark.reader_audit <original-confirmation-directory> <candidate-confirmation-directory>
.venv/bin/python -m tests.reader_smoke original
```

The audit independently verifies the document groups, source hashes, row uniqueness, paired seeds, matching model input passages, validated source IDs, cost assumptions and regenerated scores. It resamples complete agreements, pairing the new reader's predictions with the original reader's on each retrieval method. The fictional smoke test exercises three-passage retrieval and flags extractor warnings for a reviewer. It includes both built-in agreements and additional cases. These cases are authored regressions, excluded from ContractNLI.

### Runtime amendment before the first 9B score

The Qwen 3.5 MLX runner on this machine returned HTTP 501 during the synthetic warm-up. Homebrew Ollama 0.40.5 lacked its structured output library. No development claims were processed in that attempt. For 9B only, the same JSON fields are requested in plain text with thinking off. The same application validator checks IDs and labels, with no output repair or retries. Gemma used native schema enforcement. This difference further limits attribution to the model alone. The [pre-amendment reader](../benchmark/protocol_v1/challenger.py.txt) is preserved byte for byte for the Gemma pilot and original confirmation manifests. The confirmation group, decision thresholds and evidence budgets are unchanged.

## How many passages should the app read?

A separate retrieval probe used the remaining 50 development agreements in release order, all 850 claims and the same 640-token cap. No answer model ran. Recall averages the fraction of annotated spans recovered per claim over the 515 claims with evidence. A span counts if at least half its characters overlap the retrieved passages. Complete means every annotated span met this rule. Missed means none did.

| Maximum passages | Retrieval | Evidence recall | Complete | Missed |
|---:|---|---:|---:|---:|
| 3 | Dense | 48.59% | 189 | 190 |
| 3 | Graph | 48.26% | 194 | 200 |
| 12 | Dense | 75.49% | 318 | 58 |
| 12 | Graph | 77.61% | 337 | 52 |

At three passages, traversal improved recall for 34 claims and reduced it for 30. At twelve it helped 26 and hurt 5. Most of the improvement across budgets comes from reading more passages. The graph advantage at twelve is 2.12 percentage points. Finding evidence does not establish that the model interpreted or cited it correctly.

Inspect the [3,400 retrieval records](../benchmark/readers/coverage). Run `.venv/bin/python -m benchmark.coverage_audit` after setup and corpus download to check the saved results. To regenerate the retrieval ledgers with a running database use `.venv/bin/python -m benchmark.coverage`.

## Pilot decision

Each row covers the same 51 development claims per arm. F1 is the unweighted mean across the three labels. Citation recall uses the 36 claims with annotated evidence. Times are mean milliseconds per answer after warm-up, excluding document ingestion. Each slash separates dense and graph in that order.

| Reader and records | Correct | Accuracy | Macro F1 | Citation recall | Mean ms | Rejected |
|---|---:|---:|---:|---:|---:|---:|
| [Qwen 2.5 3B](../benchmark/results/dev) | 33 / 32 | 64.71% / 62.75% | .560 / .546 | 39.77% / 38.38% | 880 / 882 | 0 / 0 |
| [Gemma 3 4B](../benchmark/readers/gemma-pilot) | 24 / 24 | 47.06% / 47.06% | .219 / .219 | 57.73% / 54.95% | 1,452 / 1,487 | 1 / 1 |
| [Qwen 3.5 9B](../benchmark/readers/qwen-pilot) | 41 / 42 | 80.39% / 82.35% | .695 / .710 | 58.29% / 59.68% | 1,320 / 1,409 | 0 / 0 |

Qwen 3.5 9B advanced. On graph retrieval it corrected 13 original errors, introduced 3 and tied on 35. Graph versus dense with the same 9B reader changed just one incorrect answer to correct. Gemma missed a required citation in each arm and never predicted NotMentioned. All three agreements contributed to selection, so the pilot is an optimistic estimate.

On [twelve fictional checks](../tests/reader_smoke.py) the [original](../benchmark/readers/reader-original.jsonl) passed 11, getting the second sample's deletion duty wrong. [Qwen 3.5](../benchmark/readers/reader-qwen.jsonl) passed all 12, including both cases where the extractor warning requires a person to review the text. It cited both the rule and the exception in the first sample. These are product regressions, excluded from all accuracy calculations. Recreate them with `.venv/bin/python -m tests.reader_smoke qwen`.

Run `make study-report` after setup and corpus download to replay the development scores without making model calls. The original test comparison is verified separately with `make verify`.

## Confirmation and release decision

On eight reserved development agreements, the new reader got **106 of 136** graph answers right. The original got **73 of 136**. Graph macro F1 also increased. This satisfies both selection criteria. The demo now offers the 9B reader. The measured gain applies to this small comparison of model and instruction packages, with the same retrieved passages for each reader. The product's warning logic and optional wider check are separate.

| Reader | Retrieval | Correct | Accuracy | Macro F1 | Citation recall | Mean ms | Rejected |
|---|---|---:|---:|---:|---:|---:|---:|
| [Qwen 2.5 3B](../benchmark/readers/original-confirmation) | Dense | 74 | 54.41% | .399 | 27.51% | 766 | 1 |
| Qwen 2.5 3B | Graph | 73 | 53.68% | .394 | 30.05% | 771 | 0 |
| [Qwen 3.5 9B](../benchmark/readers/qwen-confirmation) | Dense | 105 | 77.21% | .679 | 50.79% | 1,696 | 1 |
| Qwen 3.5 9B | Graph | 106 | 77.94% | .690 | 51.32% | 1,668 | 1 |

The new reader fixed 35 graph errors and introduced 2, with 99 ties. The gain was 24.26 percentage points, with a paired agreement bootstrap interval of 18.38 to 30.15 points. On dense retrieval the new reader fixed 35 errors, introduced 4 and tied 97 times. Its gain was 22.79 points with an interval of 16.91 to 29.41. Each interval uses 5,000 resamples and seed 42. Only eight agreements contribute independent clusters. Timings reflect separate local runs under different memory pressure.

**What did the graph contribute?** Holding the 9B reader fixed, graph retrieval won twice, lost once and tied 133 times. The difference was +0.735 points with an interval of −1.47 to +2.94. With the original reader, graph lost one and tied 135. On the 63 claims with evidence, retrieval recall was 77.25% dense and 79.63% graph. Every rejection involved an ambiguous party. The reader accounted for most of the accuracy gain.

**Where did it fail?** The 9B graph reader was right on 34 of 55 supported claims, 4 of 8 contradictions and 68 of 73 neutral claims. Of 30 errors, 21 were false neutral answers. Eleven of those 21 had all annotated spans retrieved under the overlap rule. Seven had none and three had only partial coverage. This makes an inconclusive answer especially important to double-check. A larger context alone will leave some errors unresolved. The 90% target remains unmet.

For a future iteration, compare an independent check of neutral predictions with the same extra compute in each arm. Predeclare the decision rule and use fresh agreements. The sample here has already been examined and cannot serve as a new blind test. The 2,091-pair official comparison remains unchanged.

A [subsequent input audit](scope-study.md#were-the-changes-really-caused-by-traversal) found that 96 of the 136 development claims gave both 9B calls identical model requests. Two of those returned different labels, one win and one loss. The net change came from one more correct answer on the 40 changed requests. No labels or counts were replaced.
