# Persistence check

On 14 December 2026, Python 3.12, selfgraph 0.3.0 and HydraDB 0.5.0 ingested ContractNLI development document 3 (OISAIR) through insert.text with the ClauseExtractor plugin. It produced 18 relations. The insert client closed before a new Bolt driver read the persisted edges.

```cypher
MATCH (a)-[r:RELATES]->(b)
WHERE r.ns = $ns AND r.is_current = true AND (r.fa IN $ids OR r.tb IN $ids)
RETURN r.fa AS src, r.tb AS dst, r.etype AS kind, r.doc AS doc
```

Development smoke case only, with a new absolute return-or-destroy claim and k=3. Dense run d03b1af88a534df6bda5d60c0f45d83d selected c37, c36 and c16. Graph run ca129f7ee62441bbae427029d3ef90e2 replaced c16 with c38. Redacted row and zero-based half-open source spans follow.

```text
clause:c38 EXCEPTION_TO clause:c37   clause-rules-1 [6291,6301)
c37 [6027,6270)   return or destroy
c38 [6271,6609)   restricted retention
```

Qwen2.5 3B returned Contradiction and cited c37 in both arms. The graph found the exception but the model missed it in its citation. No accuracy improvement is established here. Run make smoke to repeat with a fresh namespace.

Source adapted from [ContractNLI](https://stanfordnlp.github.io/contract-nli/), Koreeda and Manning (2021), Hitachi America, Ltd., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Segmentation and relationship annotations are ours.
