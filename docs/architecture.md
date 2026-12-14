# How ClauseTrace follows a contract change

The reader answers two different questions. **Does this agreement support a promise?** needs a model to interpret the words. **Which clauses connect to this edit?** needs the links that existed before and after the change. The second question can be investigated with the language model offline.

```mermaid
flowchart TD
    A["Agreement and claim"] --> B["BGE ranks passages"]
    A --> C["Split text and preserve offsets"]
    D["Original and draft"] --> C
    D --> E["Check numbered references in each text"]
    C --> F["SelfGraph runs ClauseExtractor"]
    F --> G[("HydraDB")]
    G --> H["Read and validate stored links"]
    H --> I["Trace section paths in Python"]
    H --> J["Expand the ranked evidence"]
    B --> J
    J --> K["Local Qwen and citation checks"]
    E --> L["Impact report"]
    I --> L
    L --> M["Reviewer compares versions and exports a question"]
    K --> M
```

## Where the evidence comes from

[The extractor](../graph.py) segments the exact input into passages. It records a SHA-256 fingerprint and zero-based, end-exclusive Unicode code point offsets. SelfGraph calls the deterministic extractor during `insert.text`. The rules have access to the document alone. A fresh server-generated namespace separates each ingestion. A second Bolt connection [reads back typed relationships](proof.md) from HydraDB.

In [the sample](../cases.py), Section 7 connects the records exception in Section 6 to confidentiality in Section 3. Removing Section 6 destroys information needed to explain that connection. The original snapshot preserves both arrows.

```mermaid
flowchart LR
    S2["2 · Deletion"] -->|REFERENCES| S6["6 · Records"]
    S7["7 · Continuing duties"] -->|SURVIVES| S6
    S7 -->|SURVIVES| S3["3 · Confidentiality"]
```

These are three of the five original cross-section links. The [example export](revision.md) lists the full set and the words behind them.

## What the API returns

| Route | Input | What to inspect |
| --- | --- | --- |
| `GET /api/samples` | None | Fictional agreements and example statements |
| `POST /api/review` | `text`, `claim`, optional `expanded` | Selected passages, citations, linked follow-ups, reader, version and warnings |
| `POST /api/impact` | `before`, `after` | Added, removed and edited numbers plus separate snapshots with paths, links, missing targets and source ranges |

**Review.** [The retrieval engine](../engine.py) starts from semantic similarity. Links can bring an exception or condition into the selected passages. [The reader](../review_reader.py) uses up to three passages for a short initial review and up to twelve on an expanded or long review. The service distinguishes model citations from later follow-ups. A valid citation identifies text. A reviewer must still check the interpretation.

**Impact.** [The comparison](../impact.py) aligns numbered sections and uses breadth-first search within each snapshot. It can walk either way along a stored link and reports one shortest path to each connected section. A separate scan detects references to missing numbers. Removing a target leaves no live edge to follow. Run [the link removal control](impact.md#test-the-dependency) to isolate what the graph contributes.

**Handoff.** [The browser](../static/impact.js) checks version fingerprints and displays original source ranges. The reviewer can recheck a copy, flag a finding and export a Markdown note. A resolved reference may still change the scope of a duty.

## Boundaries

- [FastAPI](../app.py) limits input size, request rate and concurrency. Unsupported input can return 422. A busy queue can return 429. A failed graph read returns 503 and the user can retry. The service requests namespace cleanup in a finally block. Database history or a failed cleanup may retain material. Use fictional or public text only.
- A repeated section number can prevent comparison. Renumbering, implied obligations and ambiguous references need manual review. The trace describes detected links and cannot establish legal effect.
- The [test comparison](../benchmark/REPORT.md) has its own frozen reader, retrieval settings and data. Neither the impact trace nor the interactive follow-ups feed the test. [Deployment limits](deploy.md) and [third-party terms](licenses.md) apply before any pilot.
