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
