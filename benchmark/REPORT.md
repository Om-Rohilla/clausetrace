# ContractNLI evaluation

## Official test result

**55.09% with graph expansion versus 54.33% dense.** That is 16 additional correct predictions on 2,091 cases, or +0.765 percentage points. Across the 123 held-out agreements the graph arm had **37 wins, 21 losses and 2,033 ties**. A paired agreement bootstrap gives a 95% interval of approximately **0.00 to +1.58 points**. The interval touches zero. This is a modest observed gain in this run with this model, with insufficient evidence for a reliable advantage across settings.

| Test metric | Dense | Dense + HydraDB |
|---|---:|---:|
| Correct / scheduled | 1,136 / 2,091 | 1,152 / 2,091 |
| Accuracy | 54.328% | 55.093% |
| Macro F1 | 0.4573 | 0.4629 |
| Retrieved evidence recall | 75.602% | 77.486% |
| Cited evidence recall | 28.643% | 28.494% |
| Rejected predictions counted as errors | 7 | 7 |
| Mean latency | 1,402.2 ms | 1,396.6 ms |
| p50 / p95 latency | 1,283.3 / 2,510.7 ms | 1,285.8 / 2,512.2 ms |
| Query embedding tokens | 53,013 | 53,013 |
| Model input tokens | 1,510,146 | 1,505,111 |
| Model output tokens | 52,805 | 52,438 |
| API fees, local compute excluded | $0 | $0 |

The verifier rejected seven ambiguous-party results in each arm. No cases were missing. Retrieval covered more gold evidence across 1,188 evidence-bearing cases. **Citation recall fell by 0.149 points.** The model did not reliably cite the passages it saw. Only 53 of 220 contradictions were correctly classified by the graph arm. Require counsel review.

### What actually changed

Passage selection changed on 550 pairs and stayed identical on 1,541. All 37 wins and 21 losses occurred on changed selections. The graph recovered 82 gold span indices and displaced 29, counted per document and claim. The following examples are the first win and first loss in release order.

- [Win on agreement 21, nda-20](results/test/predictions.jsonl#L289-L290). The archival-copy list item c40 refers to copies that must be kept by law. Traversing ITEM_OF to c38 recovered the list introduction exempting those items from the preceding rule. Gold span 43 returned to the context. The prediction changed from NotMentioned to Entailment.
- [Loss on agreement 1, nda-8](results/test/predictions.jsonl#L27-L28). On a compelled-disclosure notice question, the graph retrieved a broad definition via a list item. The overlapping gold evidence did not change, but the answer changed from the correct Entailment to NotMentioned. More context about the wrong subject can distract the model.

[Full traces](results/test/predictions.jsonl) · [Manifest](results/test/manifest.json) · [Changes by pair](results/test/changes.json) · [Examples and links](results/test/diagnostics.json) · [Ingestion](results/test/overhead.jsonl) · [Scores and confusion matrices](results/test/summary.json)

### Compute and provenance

One original run on 14 December 2026, from approximately 12:04 to 19:21 IST. It ran to completion without restart. The host experienced a long suspension and network outage. The process measured 5,926 seconds of active runtime, about 99 minutes, including 97.54 minutes in the per-question calls. Do not treat this as uninterrupted wall time. Other local tasks, including the interactive demo, shared the host. Both arms used alternating order. The small latency difference is descriptive.

Building the shared dense index took 52.63 seconds for 298,251 input tokens. Graph ingestion added 17.44 seconds and produced 1,859 relations. At 17 claims per NDA, amortized ingestion was 25.2 ms per dense prediction and 33.5 ms per graph prediction including the shared index. Warm-up took 551 ms. No retries or external provider charges. Hardware, electricity and hosting costs are unpriced.

The manifest was written before inference. The [frozen prediction code](https://github.com/Om-Rohilla/clausetrace/tree/702a0ab) and scorer were unchanged throughout. SHA-256 values follow.

```text
98ca8e42f77aad8076eb11a155cd0d2dca918f94324f5a6369eb09b29ff7ca53  manifest.json
c2455ed435e4d4f644f2a2eccae077efefc4122756600e2c1502f469b6b23c4f  predictions.jsonl
```

## Development selection

The first three development documents in release order (3, 7 and 9) gave 51 cases per arm. All 255 responses in this corrected pilot were valid. The [raw predictions](results/dev/predictions.jsonl), [manifest](results/dev/manifest.json), [summary](results/dev/summary.json) and [paired changes](results/dev/changes.json) are included.

| Retrieval | Correct | Accuracy | Macro F1 | Retrieved evidence recall | Cited evidence recall | Mean ms |
|---|---:|---:|---:|---:|---:|---:|
| Dense 4 | 33 | 64.71% | .567 | 57.73% | 41.44% | 691 |
| Dense 8 | 30 | 58.82% | .547 | 70.93% | 40.05% | 906 |
| Dense 12 | 33 | 64.71% | .560 | 78.52% | 39.77% | 880 |
| Dense 12 with neighbors | 29 | 56.86% | .525 | 78.43% | 33.56% | 1129 |
| Dense 12 with graph | 32 | 62.75% | .546 | 82.69% | 38.38% | 882 |

Dense 12 tied for the highest accuracy and had the highest retrieval recall. We selected it before test. On development, graph traversal recovered three additional gold evidence indices across 36 gold-bearing cases. It caused one additional error on document 3, nda-17. Retrieving more relevant context did not guarantee the right answer.

An earlier pilot exposed unsupported citation strings and a sensitivity to excerpt ordering. We constrained citation selection to retrieved IDs, sorted the prompt excerpts by source position and limited expansion to the top two seeds. The published development ledger uses those changes. The test protocol was locked before the test worker began. No test feedback shaped those settings.

## Frozen method

- [Koreeda and Manning, 2021](https://aclanthology.org/2021.findings-emnlp.164/), [official ContractNLI release](https://stanfordnlp.github.io/contract-nli/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The release has 423 train, 61 development and 123 test NDAs. Each has 17 hypotheses. ZIP SHA-256 is `e03fc77bbf8b53e2976a250e81d8a294bc3d5e5fb014521e477dee9340d6287b`. The untouched test JSON SHA-256 is `460267b56052a2dc5aead98eb35eadef9e6734d5723d37b4a9790e410f812387`.
- Document text and the current hypothesis enter prediction. Gold choices and evidence indices are discarded at the reader boundary. The scorer maps each unit back to a neutral original interval. The reference labels are Entailment, Contradiction and NotMentioned.
- Both arms share the same clause units. BGE small English v1.5 ONNX at revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` uses CLS pooling, unit normalization, the BGE retrieval instruction for queries only, exact cosine and stable ranking. Each arm recomputes its query embedding.
- Graph expansion queries directed SelfGraph RELATES edges with matching namespace and active revision. The first two seeds stay. Up to two additional candidates enter before the remaining seeds. Reverse expansion is disabled for list and definition hubs. The priority order is EXCEPTION_TO, REFERENCES, SURVIVES, QUALIFIES, USES_DEFINITION and ITEM_OF. A neighbor control on development tries adjacent units. Disabled traversal is asserted equivalent to dense retrieval on every pilot claim.
- Both prompts sort selected units into document order and contain no graph output. Both use a shared limit of 640 BGE WordPiece tokens for passages including per-unit special tokens. This is separate from the 4,096-token Qwen window. Actual provider input and output counts are logged per request. Qwen2.5 3B runs through local Ollama, temperature zero, seed 42, at most 100 generated tokens, no retries, concurrency one. Order alternates by question and agreement. Prefix caching by the local runtime can affect timing. No stored answers are reused in fresh runs.
- Accuracy divides the number of exact choices by the full scheduled count. Missing and invalid predictions count as errors. Confusion rows and columns follow the label order above with an additional invalid column. Macro F1 averages the three one-vs-rest F1 scores. A hit covers at least half of the original annotated span in characters, summed across nonoverlapping selected units. Evidence recall averages each case's hit fraction over gold-bearing cases. Citation recall uses cited units only. The paired delta is graph minus dense. The percentile interval resamples whole agreements with replacement 5,000 times at seed 42.
- Timings include query embedding, retrieval, generation and validation. Indexing, model warm-up and ledger writes are separate. Setup and ingestion counts are in overhead.jsonl. The warm-up probe is not a guaranteed cold model start. On 14 December 2026, local model API fees were $0 for embeddings, graph extraction and inference. Electricity, hardware, network and labor are unpriced. The corrected pilot suggested about 62 minutes of inference plus indexing for 4,182 calls on an unloaded machine. Wall time can be much longer when sharing compute or suspending the host.
- Run `make report` to audit committed records without inference and `make report RUN=runs/<directory>` for another matching run. The auditor checks frozen content hashes, per-row IDs, passage membership, seed equivalence and paired counts independently of the scorer. See [setup and fresh runs](../README.md#reproduce-the-comparison).
