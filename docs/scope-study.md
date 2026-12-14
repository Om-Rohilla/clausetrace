# Can clause structure recover missing evidence?

This follow-up stays outside the [original comparison](../benchmark/REPORT.md) and the [earlier reader study](reader-study.md). No new test inference, no tuning against test results and no replacement of the official score.

## Decisions before scoring

1. Try one alternate legal interpretation instruction on the first three development documents, all 51 **dense** calls. Keep the 9B model and identical dense inputs. Adopt the alternate for both arms only if it beats 41 correct and at least matches the earlier dense macro F1. Choosing on dense protects the baseline.
2. Develop retrieval on the 50 development agreements already used for the passage budget study. Compare the frozen dense and one-hop graph, a positional neighbor control and new document-only structural traversal. Use twelve passages and a 640-token cap for every method. Evaluate recall, complete recovery, regressions and missing evidence. Freeze the best structural candidate by mean evidence recall before running the answer comparison. If none beats the old graph on recall, retain the old graph.
3. Reserve the first eight complete **training split** agreements in release order for this new answer comparison. No fitting on those agreements. Include every hypothesis, 136 claims per arm, even failures. This is a small internal experiment on public training material, with possible pretraining exposure. It cannot establish performance on an unseen test set. Use the same Qwen 3.5 9B digest, instructions, passages budget, validation, temperature and concurrency for both arms. Alternate order and do fresh calls even when inputs match. No model retries. Bootstrap complete agreements with seed 42. Report all paired outcomes regardless of direction.
4. Consider deployment of new traversal only if accuracy, macro F1 and evidence recall improve over dense, and the fictional regressions pass. Preserve the working application if the evidence is weak. No minimum gain or 90% accuracy is assumed.

## Structure controls

A new [SelfGraph extractor](../scope_graph.py) extends the original document-only extractor. It adds hierarchical list introductions, explicit clause references, split-sentence continuations and local qualifications. These links describe candidate reading context. A reference or continuation does not prove a legal interpretation. The new edges keep offsets and a distinct method tag. SelfGraph stores them in a new HydraDB namespace for each agreement. The application never receives training annotations.

The new policies keep the top two passages and the endpoint of any accepted link. They follow one hop from up to three or six dense seeds and allow at most two or four replacements respectively. The second endpoint has to fit under both caps. A list item can recover its governing sentence. A list heading cannot fan out to all its items. Edge type, seed rank and the target's position in the original dense order determine priority. The positional control adds up to two adjacent passages with the original neighbor function. It is a retrieval control only. Each development retrieval query checks disabled traversal against dense.

## Frozen selection

The alternate instruction scored 40 of 51 on dense retrieval with macro F1 of .7081. The current reader scored 41 of 51 and .6952. Accuracy failed the gate, so both arms keep the current instruction. The alternate pilot measured about 245 seconds for 51 calls including embedding and a model load, with concurrent local activity. At that rate, 4,182 calls could take roughly 5.6 hours. This study does not rerun the official test.

Of 850 development claims, 515 had annotated spans. Complete means every annotated span had at least 50% of its characters covered. Missed means no span met that threshold. The final columns count individual spans gained and lost against dense.

| Policy | Mean recall | Complete | Missed | Gained | Lost |
|---|---:|---:|---:|---:|---:|
| Dense | 75.49% | 318 | 58 | 0 | 0 |
| Adjacent passages | 74.11% | 316 | 66 | 60 | 62 |
| Original graph | 77.61% | 337 | 52 | 36 | 12 |
| Narrow traversal | 78.11% | 347 | 55 | 40 | 15 |
| Broad traversal | 77.88% | 348 | 57 | 62 | 40 |

Narrow traversal wins the selection measure. It improved coverage for 40 claims and reduced coverage for 9. Compared with the original graph, it also missed all evidence on three more claims. Broad traversal displaced too much evidence. These are tuning results and say nothing by themselves about answer accuracy. Freeze narrow traversal and the current instructions for the first eight training agreements.

## Separate development diagnostic

The one-hop graph can only retrieve what it links. An uncapped union of all incident links and the twelve dense passages covered 84.82% of annotated evidence on these same 50 development agreements. This is an upper bound on evidence coverage for this frontier, not a fair answer arm or an accuracy ceiling.

To test which links deserve space, score the text at both endpoints together with the frozen BGE model. Compare against the same joint scoring of adjacent pairs. In both controls start from the same twelve dense passages, require a joint score above the sixth dense passage, and allow up to three replacements within the same two caps. Protect the first two seeds and the origin of any accepted link. Keep results separate from the frozen answer comparison, even if this development diagnostic scores better. No additional answer calls and no annotation fields during selection.

Joint scoring linked passages recovered 78.06% of evidence, with 348 complete and 58 missed. Joint scoring adjacent passages recovered 72.98%, with 317 complete and 75 missed. Linked pairs improved 55 cases and worsened 19 relative to dense. Adjacent pairs improved 48 and worsened 51. Joint scoring cost about 275 seconds for the two controls together on the local machine under concurrent load. Pair text longer than 512 BGE tokens was ineligible. The simpler narrow traversal recovered slightly more evidence on average, so extra embedding calls are difficult to justify.

## Reproduce this study

Follow the repository setup and ContractNLI terms first. Use `make corpus` to obtain the verified data. Replaying the saved comparisons needs the local Python environment and the corpus, with no Ollama or database calls. For new inference start HydraDB and Ollama, install the 9B revision described in the README and run the following modules. Use the actual printed directories in place of the examples. The original test commands are separate.

```sh
.venv/bin/python -m benchmark.scope.prompt
.venv/bin/python -m benchmark.scope.probe
.venv/bin/python -m benchmark.scope.selection runs/scope-retrieval-<id> runs/scope-pilot-<id>
.venv/bin/python -m benchmark.scope.run runs/scope-retrieval-<id> runs/scope-pilot-<id>
```

To resume a partial answer comparison after the writer stops, append `--resume scope-answer-<id>` to that last command. The directory name must match an incomplete run with the same manifest and an intact ledger prefix. A recorded failure stays in the denominator. For a local replay, copy your three run directories to a new directory under runs, renaming them pilot, probe and answers respectively. Use `.venv/bin/python -m benchmark.scope.audit runs/<new-directory> --write` to score those inputs.

The independent pair diagnostic uses the committed development probe as its fixed graph input. Use `.venv/bin/python -m benchmark.scope.context` to regenerate the pair scores, then `.venv/bin/python -m benchmark.scope.context_report runs/scope-pairs-<id> --write` to score them. The [recorded eligible pairs](../benchmark/scope/records/pairs) include scores and IDs. The [retrieval probe](../benchmark/scope/records/probe) stores ranks, sizes and the returned link types, endpoints and offsets. The [alternate instruction screen](../benchmark/scope/records/pilot) stores the 51 dense predictions.

## How often did the model get every required passage?

On the 515 evidence-bearing development claims, narrow traversal recovered all annotated spans on 347 (67.38%), compared with 318 (61.75%) for dense. That is **29 additional complete evidence sets**, or +5.63 percentage points. Mean span recall increased by 2.62 points. Agreement-level bootstrap intervals were +3.17 to +8.22 points for complete recovery and +1.30 to +3.97 for mean recall. These descriptive intervals resample all 50 development agreements together with their evidence-bearing claims 5,000 times, seed 42. They do not correct for selecting a method on the same data.

[First improvement and first regression in release order](../benchmark/scope/records/impact.json) · Recompute with `.venv/bin/python -m benchmark.scope.impact`.

- Agreement 20, nda-12. Similarity found the list item about independently developed information. Traversal recovered its introductory exclusion at c9, so a reader can see what the list means.
- Agreement 33, nda-8. The list item at c39 led back to a general exclusions heading at c36. That displaced c25, the introductory disclosure language. A real structural link can be unhelpful for the current statement.

Both examples concern the supplied evidence. No classification win or loss is inferred from either example.

## Decision on the 136 paired training claims

**Keep the deployed retriever.** In this internal check, the new traversal lost one net answer and had lower macro F1. The original official result and working demo remain unchanged. The comparison includes all 272 new predictions on training agreements 34, 86, 87, 88, 89, 91, 92 and 93, each with 17 claims. This group differs from the previous eight development agreements. It cannot support a comparison of graph versions across experiments.

| Measure | Dense | Narrow graph |
|---|---:|---:|
| Correct | 105 / 136 | 104 / 136 |
| Exact accuracy | 77.21% | 76.47% |
| Macro F1 | .6993 | .6918 |
| Evidence recall on 82 claims | 82.05% | 82.46% |
| Citation recall on 82 claims | 57.42% | 54.98% |
| Malformed / ambiguous party | 2 / 2 | 1 / 2 |
| Mean answer time | 2,983 ms | 3,176 ms |
| Median / p95 | 3,126 / 5,424 ms | 3,333 / 5,483 ms |
| Model input / output tokens | 128,107 / 2,067 | 127,773 / 2,060 |

The graph won once, lost twice and tied 133 times. The observed −0.735 point difference has an agreement bootstrap interval of −2.94 to +1.47 points. All invalid answers counted as incorrect. The common embedding pass took 4.64 seconds and graph construction took 1.94 seconds, about 34 and 14 ms per claim respectively. Model warm-up took 5.69 seconds. Total elapsed time was about 852 seconds, including other local activity during the run. Both arms had zero API fees. Machine time and electricity were unpriced.

### Were the changes really caused by traversal?

Reconstructing each pair of model requests found 99 identical inputs and 37 different inputs. Both losses came on identical requests (34, nda-10 and 91, nda-4). Even with temperature zero, the runner issued different labels. The single win (86, nda-16) had different inputs and a malformed dense response. It is weak evidence of better reasoning. On 86, nda-20, the graph recovered a list introduction but the model still returned NotMentioned. No pairs were removed or re-scored.

For comparison the prior 9B development confirmation had 96 identical inputs, including one win and one loss. The other 40 had different inputs and one win. Treat small deltas cautiously. In a future independent study, predeclare repeated inference or explicitly share a single decision for byte-identical inputs, with separate latency accounting. The current ledgers keep both original calls.

[Manifest and predictions](../benchmark/scope/records/answers) · [Full matrices and costs](../benchmark/scope/records/summary.json) · [Recovered and lost spans](../benchmark/scope/records/changes.json). Run `make scope-report` for offline verification including the reconstructed inputs and the retrieval diagnostics.
