# ContractNLI evaluation

The full test run is in progress. No test advantage is claimed. The following results are development only.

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
