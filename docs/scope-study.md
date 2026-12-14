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
