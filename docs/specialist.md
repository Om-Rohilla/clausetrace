# Can an NDA specialist use the retrieved evidence?

This is a development experiment only. The [official comparison](../benchmark/REPORT.md), production reader and graph stay frozen. No new test calls. We use the MIT-tagged [weighted](https://huggingface.co/Agreemind/contractnli-legalbert-nda-weighted) and [standard](https://huggingface.co/Agreemind/contractnli-legalbert-nda-standard) Legal-BERT checkpoints from Agreemind. Their cards document 423 training, 61 development and 123 test agreements and early stopping. We cannot independently audit the training data. Assume development exposure, including via model selection. Their span-level metrics cannot be compared directly to our agreement-level decisions. No training examples are scored.

## Protocol before inference

* Use the official [ContractNLI](https://stanfordnlp.github.io/contract-nli/) development split in release order. The first 11 agreements (187 claims) form the selection group. Read dense inputs only. The other 50 (850 claims) were used for retrieval development previously. This is internal validation, never a fresh holdout.
* Reuse the exact saved passage IDs from the previous BGE and HydraDB runs. Keep every hypothesis, original clause text, at most twelve passages and the original 640 BGE token cap. No answers, annotations or path descriptions go into inference. Only the scorer sees annotations.
* Compare two ways to present passages in document order. Score one clause at a time or pack consecutive selected clauses greedily into windows up to 512 model tokens including the hypothesis and special tokens. No silent truncation. Classify hypothesis first as specified by the cards. Choose the window with the greatest probability of either decisive class, taking its larger class only above a threshold. Test thresholds 0.4, 0.5, 0.6, 0.7, 0.8 and 0.9. Also test the arithmetic mean of both models' distributions. Select by dense accuracy, then macro F1, then prefer a single checkpoint, packed windows and lower thresholds. No graph scores enter selection.
* Lock the winning recipe before scoring the remaining 50. Compare dense, the original graph, positional neighbors and the prior narrow traversal. Narrow versus dense is the primary development contrast because narrow won the earlier evidence study. Show all arms. Reuse identical window outputs across arms. Compare accuracy with a paired agreement bootstrap (5,000 samples, seed 42), macro F1, confusion and evidence coverage. Count missing decisions as wrong. Reject incomplete ledgers for release.
* The classifier gives a label without verified pinpoint citations. Its winning window is a candidate for inspection only. No automatic deployment and no substitution into the competition result. Local model compute consumes time and power, with no API charges. Replay cannot measure live end-to-end latency.

## Safety gate

Six fictional claims each have three tiny premises in a [separate check](../benchmark/specialist/sensitivity.py). The first repeats the claim, the second conflicts with it and the third discusses governing law. Count actual label changes when the rule reverses, as well as correct decisions. All three cases should work for each claim before considering the model for further product testing. This diagnostic supplies no development score and cannot change the recipe.

## Repeat the experiment

Use the repository setup and verified development corpus. The following steps create an isolated environment because Transformers and the app require different versions of the tokenizer library. Weights stay on disk outside Git. No remote model code is required. The project environment constructs inputs, the isolated environment only receives token pairs and opaque window identifiers, and a separate offline process scores the returned probabilities. The weight downloader uses revision pins and SHA-256 checks.

```sh
.venv/bin/python -m venv .local/specialist
.local/specialist/bin/python -m pip install -r requirements-specialist.txt
.venv/bin/python -m benchmark.specialist.model
export HF_HUB_OFFLINE=1
root=runs/specialist
.venv/bin/python -m benchmark.specialist.inputs pilot "$root/pilot"
.local/specialist/bin/python -m benchmark.specialist.infer "$root/pilot" weighted standard
.venv/bin/python -m benchmark.specialist.score pilot "$root"
cat "$root/choice.json"
```

The selected model determines which weights to run. Pass both names for a mean ensemble. Replace the example below with the choice above if it differs. Use a new directory to start a new experiment. A stopped inference process can resume after its last complete batch with identical inputs, model, code and runtime.

```sh
.venv/bin/python -m benchmark.specialist.inputs compare "$root/compare"
.venv/bin/python -m benchmark.specialist.sensitivity prepare "$root/safety"
.local/specialist/bin/python -m benchmark.specialist.infer "$root/safety" weighted
.venv/bin/python -m benchmark.specialist.sensitivity report "$root/safety"
.local/specialist/bin/python -m benchmark.specialist.infer "$root/compare" weighted
.venv/bin/python -m benchmark.specialist.score compare "$root"
```

## Dense selection and safety

With all 187 dense development claims, the best weighted model got 106 right (56.68%). It packed passages and required a probability above 0.8. The best standard classifier got 102 and the best mean ensemble got 104. The weighted model made 68 false decisive calls on 88 silent cases. On the same documents the saved 9B dense reader got 146 right. The specialist has no evidence of an advantage over the live model.

On the six fictional pairs, **zero** predictions changed when the premise reversed. Overall it scored 8/18 including the unrelated controls. One example is a direct ban on sharing drawings with outside advisers. The model concluded sharing was permitted. Do not deploy this classifier for new claims. Finish the predeclared comparison to learn how the same classifier responds to real graph expansion.

## Verify without inference

Run `make specialist-report` after setup and corpus download. The verifier checks the recorded window identifiers, model revisions, probabilities, aggregate scores, file fingerprints and paired changes against the saved retrievals. When the pinned tokenizer is available it also rebuilds the exact input token arrays and checks their hashes. No contract text or token arrays are distributed with the predictions. Missing, duplicate or malformed windows fail the release check. No failed examples were removed.

Model execution used float32 on CPU in a separate Python 3.12 environment. The runner can also use Apple Metal if available. Other hardware can produce different floating point outputs. Timings in the ledger cover local batches, including padding and device transfer, with repeated inputs shared between arms. They exclude setup, earlier ingestion and retrieval. No live response latency can be inferred from them. The score is exact three-class accuracy per agreement and claim. Confusion matrix rows are Entailment, Contradiction and NotMentioned. Columns follow the same order with an extra invalid column. Evidence recall uses the original half-span character overlap rule.

## All 850 paired development claims

| Retrieval | Correct | Accuracy | Macro F1 | Wins / losses / ties vs dense | Difference in points (95% interval) |
|---|---:|---:|---:|---|---|
| Dense | 514 | 60.47% | .5251 | — | — |
| Original graph | 513 | 60.35% | .5217 | 3 / 4 / 843 | −0.12 (−0.59 to +0.35) |
| Adjacent passages | 508 | 59.76% | .5143 | 23 / 29 / 798 | −0.71 (−3.41 to +1.76) |
| Narrow traversal | 511 | 60.12% | .5217 | 4 / 7 / 839 | −0.35 (−0.94 to +0.24) |

The CPU took 376.758 seconds across batches for 3,428 unique comparison windows. All 3,400 arm decisions are accounted for. No test predictions changed.

**Better evidence rarely changed the decision.** Narrow retrieval changed the input for 328 claims and the predicted label for only 12. On the 40 claims with higher evidence recall, the prediction stayed the same 38 times and went from correct to wrong twice. On dense inputs the model identified only 46 of 335 silent cases. Even 765 correct answers, the 90% target here, would require 251 more than dense achieved. The input change alone is unlikely to solve this reader's tendency to overstate support.

Keep the current live reader. A future candidate should pass the fictional reversal and silence checks before a larger study. Any new accuracy estimate needs an independent evaluation. The [separate list traversal study](governing-clauses.md) measures evidence coverage only.

[Selection grid](../benchmark/specialist/records/selection.json) · [Window probabilities](../benchmark/specialist/records/compare/weighted.jsonl) · [Matrices and token counts](../benchmark/specialist/records/results.json) · [Every changed decision](../benchmark/specialist/records/changes.json) · [Fictional checks](../benchmark/specialist/records/safety/sensitivity.json)
