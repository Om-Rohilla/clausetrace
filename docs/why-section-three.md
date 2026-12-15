# I deleted Section 6. Why did ClauseTrace flag Section 3?

**Tracing contract edits with SelfGraph and HydraDB**<br>
Om Rohilla · ClauseTrace engineering blog · 15 December 2026

[Read the two-column PDF](ClauseTrace.pdf) · [Read on X](https://x.com/rhllom/status/2132754395523936363) · [Watch the annotated demo](https://x.com/rhllom/status/2132750565100966338) · [Inspect the predictions](../benchmark/results/test/predictions.jsonl) · [Run the experiment](../README.md#reproduce-the-comparison)

**Abstract** — Deleting an exception can change how an unchanged clause should be read. ClauseTrace preserves the links present before an edit and uses them to identify passages for review. In a controlled example, removing one reference eliminated an indirect finding while leaving both direct warnings intact. In a separate experiment on 2,091 ContractNLI claims, adding graph retrieval to a dense baseline increased accuracy from 54.33% to 55.09%. The 95% interval for the difference included zero. The most informative result was the gap between finding relevant evidence and citing it.

**Index terms** — Contract analysis, graph retrieval, natural language inference, evidence attribution.

## I. The clause nobody edited

Imagine a sales rep about to tell a customer, “When the deal ends, we’ll delete every copy.” I wrote a [short NDA for two fictional companies, Northstar and Finch](../cases.py), to see what it would take to check that promise. Here is Section 2.

> When this deal ends, the Recipient must delete every copy of the Confidential Information, subject to Section 6.

Section 6 allows one encrypted archive for statutory recordkeeping. I made a copy of the agreement and deleted that exception. A search for “Section 6” found two references left behind, in Sections 2 and 7. ClauseTrace also flagged Section 3. Nobody had edited it. It never mentioned Section 6.

![The original NDA with the archive exception highlighted and its linked sources visible](workspace.png)

*Fig. 1. The sample review separates passages the model cited from evidence a reviewer can follow up.*

I found the connection in a single sentence in Section 7.

> The confidentiality obligations in Section 3 continue for any copy kept under Section 6 after the deal ends.

Try deleting just “for any copy kept under Section 6” from that sentence. The missing reference disappears. The words limiting the continuing duty to the archived copy disappear too. I’d ask counsel whether that broader wording was intended. A report showing zero broken references would have missed the reason to ask.

## II. Preserving the path through an edit

### A. Building two snapshots

The [extractor](../graph.py) splits each version into passages and retains character offsets into the source. During ingestion, SelfGraph [2] runs deterministic rules for explicit references, exceptions, definitions, qualifications, lists and continuing duties. Each version gets a fresh namespace in HydraDB [3]. After the insert client closes, a new Bolt connection reads the stored relationships. ClauseTrace checks the count and source ranges before displaying a path.

I align sections by number and compare their text. In the original snapshot, removed and edited sections start a breadth-first search. In the draft, added and edited sections start a separate search. Traversal runs in Python and can follow a link in either direction. The display preserves the stored arrows. This prevents a path from mixing edges that never coexisted in either document.

![Section 7 points to the deleted records clause and the unchanged confidentiality clause](clause-path.png)

*Fig. 2. Both arrows represent SURVIVES relationships. From Section 6 the search walks backwards to Section 7, then forwards to Section 3. The diagram isolates two of the original five links.*

### B. Removing a link as a control

I removed the reference to Section 3 from both inputs, then repeated the same deletion of Section 6. If the extra finding depended on that reference, only Section 3 should disappear. That is what the [integration test](../tests/impact_proof.py) observed.

**Table I. Results of the fictional edit and control**

| Edit | Sections with unresolved references | Other sections reached from the change |
|---|---|---|
| Delete Section 6 | 2 and 7 | 2 and 7 directly, 3 via 7 |
| Repeat without the 7 → 3 link in either input | 2 and 7 | 2 and 7 only |
| Delete Section 6 and edit the references in 2 and 7 | None detected | 3, adjacent to edited Section 7 |

![The impact screen shows the unchanged wording in Section 3 and the two stored links](indirect.png)

*Fig. 3. The reviewer can inspect the exact path and source text before exporting a [question for counsel](revision.md). The control tests the dependency on this one link. It cannot establish legal effect or the superiority of one database over another.*

## III. Does following a link improve the answer?

The edit test establishes why an item appeared on a review list. I used ContractNLI [1] to measure a different outcome. Given an NDA and a statement, can the model correctly label it as entailed, contradicted or unmentioned?

### A. Paired comparison

I used all 123 official test agreements and all 17 claims per agreement. Both systems started with the same original passages, ranked by exact cosine similarity using BGE-small-en-v1.5 embeddings. I chose a limit of 12 passages on the development split and froze the configuration before testing.

Graph retrieval kept the first two hits and followed one hop through HydraDB. Up to two linked passages could displace lower-ranked hits. Both systems used the same 640-token evidence cap, original document order, prompt and local Qwen 2.5 3B reader. The prompt contained no graph labels. Each claim ran once per system, in alternating order. Seven rejected answers per system counted as errors. The current interactive reader is a separate Qwen 3.5 9B configuration.

### B. Measures

For each claim I subtracted the baseline correctness indicator from the graph correctness indicator. A win contributes +1, a loss contributes −1 and a tie contributes zero. I averaged those differences over the 2,091 pairs. To keep claims from the same NDA together, the scorer resampled whole agreements 5,000 times with seed 42 and used the 2.5th and 97.5th percentiles [4].

For the 1,188 claims with annotated evidence, a span counted as recovered when selected text covered at least half of its characters. I calculated recall within each claim and averaged across claims. Repeating that calculation with only cited passages measures citation recall.

## IV. Results

**Table II. Full ContractNLI test split, one local run**

| Measure | Dense retrieval | Dense + graph |
|---|---:|---:|
| Correct / scheduled | 1,136 / 2,091 | 1,152 / 2,091 |
| Accuracy | 54.33% | 55.09% |
| Macro F1 | 0.4573 | 0.4629 |
| Retrieved evidence recall | 75.60% | 77.49% |
| Cited evidence recall | 28.64% | 28.49% |
| Mean latency per question | 1,402.2 ms | 1,396.6 ms |
| 95th percentile latency | 2,510.7 ms | 2,512.2 ms |

Graph expansion changed the selected passages on 550 claims. It improved 37 answers and hurt 21. Across the full split, 2,033 pairs tied on correctness. The net gain was 16/2,091, or **0.765 percentage points**. The paired 95% interval ran from approximately 0.00 to +1.58 points. This leaves open the possibility of no average gain.

![Histogram of net correct answers per NDA. One scored minus two, 14 minus one, 86 tied, 14 plus one, six plus two and two plus three.](agreement-margins.png)

*Fig. 4. Exploratory agreement-level analysis. The graph scored higher on 22 NDAs and lower on 15. The other 86 had equal totals. Opposing changes can cancel within one agreement.*

I wanted to know how many of those 16 extra correct answers came from questions about keeping copies. Claim nda-20 asks whether a recipient may keep some information after return or destruction. Across 123 NDAs, graph retrieval won 11 pairs and lost two on this claim. That single question accounts for nine of the 16 net gains. I examined the breakdown **after** the run. It suggests a question to test on fresh data, and should not be read as a prespecified subgroup result.

![Dense and graph retrieval recall rose from 75.60 to 77.49 percent while citation recall fell from 28.64 to 28.49 percent](evidence-outcomes.png)

*Fig. 5. The graph recovered more annotated text on average. The model cited a slightly smaller share. Retrieval alone cannot establish which words determined the answer.*

Latency excludes indexing. The shared dense index took 52.63 seconds to build. Graph ingestion added 17.44 seconds for 1,859 relationships. Both systems ran locally with zero provider fees. Hardware and electricity were unpriced. The small timing difference does not establish a speed advantage.

## V. One win and one failure

**Agreement 21, claim nda-20.** Both methods found the item about records that must be kept by law. Dense retrieval missed the sentence introducing the list. Following c40 → ITEM_OF → c38 recovered the exemption. The model changed its answer from NotMentioned to Entailment and cited c38, c39 and c40. [Inspect both predictions](../benchmark/results/test/predictions.jsonl#L289-L290).

**Agreement 1, claim nda-8.** A question about notice before compelled disclosure went the other way. A list link introduced a broad definition. Coverage of the annotated evidence stayed the same, yet the answer changed from the correct Entailment to NotMentioned. The records reveal the change in context. They cannot tell us precisely why the model changed its mind. [Inspect both predictions](../benchmark/results/test/predictions.jsonl#L27-L28).

## VI. Limits and next experiment

Section numbers are a fragile way to align heavily rewritten documents. An implied duty may have no explicit reference. A correct source range can still accompany a wrong interpretation. That is why I keep citations, suggested follow-ups and reviewer notes separate in the export.

The next test I’d run is a [supervised comparison with contracts analysts](pilot.md). Have counsel mark the controlling clauses in 20 historical NDAs in an approved private environment. Randomize which analyst uses ClauseTrace or ordinary search. Measure missed exceptions, citation errors and minutes to a handoff counsel accepts. No customer savings or willingness to pay have been measured.

For the fictional review, the most useful output is a question a lawyer can answer. **If we drop the archive exception, which confidentiality duties should survive?**

## Reproduction

From a [fresh checkout](../README.md#run-locally), run `make check-release` to verify the saved files. Run `python3 scripts/article_counts.py` for the agreement histogram and every claim’s wins and losses. Run `make graph-demo` for the link control with a local HydraDB instance.

After reviewing the [dataset terms](https://stanfordnlp.github.io/contract-nli/#download), use `make corpus` and `make verify` to recount the saved predictions. To run fresh inference after setup, use `make db` and `make eval`. [Protocol, hashes and limits](../benchmark/REPORT.md) · [Analysis script](../scripts/article_counts.py).

## References

[1] Y. Koreeda and C. D. Manning, “[ContractNLI: A Dataset for Document-level Natural Language Inference for Contracts](https://aclanthology.org/2021.findings-emnlp.164/),” *Findings of EMNLP*, 2021, doi: 10.18653/v1/2021.findings-emnlp.164.

[2] HydraDB, [SelfGraph](https://github.com/hydra-db/selfgraph), version 0.3.0, software.

[3] HydraDB, [HydraDB](https://github.com/hydra-db/hydradb), version 0.5.0, software.

[4] O. Rohilla, [ClauseTrace evaluation protocol and results](../benchmark/REPORT.md), 2026. [Scoring implementation](../benchmark/report.py) · [Run manifest](../benchmark/results/test/manifest.json) · [Paired changes](../benchmark/results/test/changes.json).
