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
# For the last run use the selected reader name, gemma or qwen.
.venv/bin/python -m benchmark.challenge <reader> confirmation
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
