# What breaks if we delete Section 6?

A customer wants every copy deleted. Section 6 lets Finch keep one encrypted archive for statutory recordkeeping. The deal desk proposes deleting that exception. What else needs a second look?

![A proposed deletion leaves two references pointing to a missing target](missing.png)

## Try the change

Open [Northstar × Finch](https://disciplines-immigration-cassette-isaac.trycloudflare.com/overview.html) and select **Open sample review**. The agreement is fictional. Choose **What changes without Section 6?** This previews a copy with only the records section removed.

| Source | What to inspect |
| --- | --- |
| Section 2 | The deletion rule still says “subject to Section 6”. |
| Section 7 | The continuing duty still applies to a copy kept “under Section 6”. |
| Section 3 | The wording is unchanged. Both Section 3 and Section 6 were targets of Section 7. Does the confidentiality duty now cover more than the archived copy? |

Select Section 3. The two arrows below preserve the stored directions. An analyst can follow one link backwards and the second forwards. Neither arrow establishes a legal conclusion.

![Two links point from Section 7 to Sections 6 and 3](indirect.png)

Open **How HydraDB traced this edit** to inspect the insert call, parameterized query, extracted relationship types and source ranges. Select **Preview reference edits** and read Section 7 again. Removing the words “for any copy kept under Section 6” leaves the continuing duty without that qualification. The software can confirm that the two references have gone. A reviewer still has to decide whether the broader wording is intended.

Select **Run check on copy** for a fresh model read. Compare the two results, then **Prepare counsel note**. [The downloaded Markdown](revision.md) includes the question, source spans, both document fingerprints, links and changes. Use the agreement selector to reopen the original. For other numbered agreements use **Edit a copy → Preview impact**. The two suggested edits are specific to the Northstar sample.

## Test the dependency

From the repository root, with Python 3.12, Make, OpenSSL and Docker Compose available and Docker running, run the following. This installs the graph dependencies in a virtual environment, creates a private token if needed, starts HydraDB on loopback and waits for an authenticated query. It needs no model weights, Ollama or ContractNLI data.

```sh
make graph-demo
```

With the database still running, use `make impact-proof` to repeat just the check. Use `docker compose stop db` when finished if the app is no longer using it. The default Bolt port is 7687. To use a separate port, set both `BOLT_PORT` and `BOLT_URI` in the same shell, for example `export BOLT_PORT=28687 BOLT_URI=bolt://127.0.0.1:28687`.

The [test](../tests/impact_proof.py) builds three pairs of graphs through SelfGraph and reads the results from HydraDB. These are observations from one scripted sample.

| Change | Missing targets in draft | Other sections reached |
| --- | --- | --- |
| Remove Section 6 | 2 and 7 each point to 6 | 2 and 7 directly, 3 via 7 |
| Repeat after removing the 7 → 3 reference from both inputs | Same two references | 2 and 7 only |
| Remove 6 and edit the references in 2 and 7 | None detected | 3 is adjacent to edited Section 7 |

The reference scan explains the two warnings. It cannot explain the extra Section 3 row. That row depends on the original stored links. The control shows the effect of removing a link, without implying a measured accuracy gain or superiority over another graph database.

## Implementation and limits

1. [POST /api/impact](../app.py) accepts two plain strings named `before` and `after`. Each is limited to 20–12,000 characters and 180 passages. The combined request is limited to 60 KB. Only use fictional or public text. The demo shares a queue with claim checks.
2. [ClauseExtractor](../graph.py) runs in SelfGraph for each version. The server isolates each document in a fresh namespace and reads the relationships through a new Bolt connection. It checks the returned count, endpoints, extractor method and original character ranges. Each namespace gets a cleanup request. Database history and failures may leave traces.
3. [impact.py](../impact.py) groups the validated links by numbered section. A breadth-first search from changed sections in each snapshot finds a shortest path to each connected section. The two versions are traversed separately. The UI picks a shorter path when both exist and retains the stored arrows. Broken targets are checked against the numbered text separately because a missing section cannot supply a live edge.
4. [The browser](../static/impact.js) checks the fingerprints and slices the original strings at zero-based, end-exclusive Unicode code point offsets. It presents one path per linked section and exposes the cross-section link lists for inspection. On graph failure it offers a retry and issues no report. `make outage` checks the 503 behavior using an isolated database.
5. Run `make impact-browser` after the [browser and accessibility setup](../README.md#run-locally) with the 9B demo service running. This uses the two samples, exercises failure and retry, inspects the downloaded note, checks seven viewport widths and runs automated accessibility rules.

Alignment uses section numbers. Renumbering, repeated or empty headings, preambles, textual references, grouped references and implicit duties need human review. Text edits can change scope even if every reference resolves. The graph comparison runs separately from Qwen and the [published ContractNLI benchmark](../benchmark/REPORT.md). That benchmark measures claim classification. It does not measure draft review quality.
