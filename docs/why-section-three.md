# I deleted Section 6. Why was ClauseTrace asking me to read Section 3?

*Om Rohilla · 15 December 2026 · ClauseTrace engineering blog*

I built ClauseTrace around a question a sales rep might ask before signing a deal. If a customer asks us to delete every copy of their data when the deal ends, can we agree?

In the [fictional NDA I used for the demo](../cases.py), Section 2 looks reassuring until the last few words.

> When this deal ends, the Recipient must delete every copy of the Confidential Information, subject to §6.

Section 6 lets the recipient keep one encrypted archive for statutory recordkeeping. The promise is too broad. So I made a copy of the agreement and deleted Section 6.

Two references broke. Section 2 still said “subject to §6”. Section 7 still mentioned a copy kept under §6. A search for that number would have found both.

The third section on the review list was harder to explain. **Section 3 hadn’t changed and it never mentioned Section 6.**

![ClauseTrace shows how Section 7 connects the two sections](indirect.png)

## The smallest edit that explained the result

Here’s Section 7 in the original agreement.

> The confidentiality obligations in §3 continue for any copy kept under §6 after the deal ends.

If I clean up the broken reference by removing “for any copy kept under §6”, what exactly am I asking the recipient to keep confidential after the deal ends? I may have widened the obligation. I’d want a lawyer to check that before anyone sends the revision.

For this case the original agreement is as important as the draft. Once Section 6 disappears, so does the link that explains why Section 3 deserves attention.

My [SelfGraph extractor](../graph.py) records both references in Section 7 with their source offsets. It writes each version to a separate namespace in HydraDB. I close the insert client, open a new Bolt connection and read the stored links. The [comparison code](../impact.py) walks them in Python. It follows the first arrow backwards and the second forwards.

```text
§6  ←  SURVIVES  ←  §7  →  SURVIVES  →  §3
```

I wanted to know whether that path actually caused the extra finding. I removed the reference to Section 3 from **both** versions and repeated the deletion. The same two warnings appeared. Section 3 dropped off the list.

You can [run this control](impact.md#test-the-dependency) with `make graph-demo`. It needs no language model. It tests one dependency in a deliberately small agreement. Real documents have messy numbering and implied duties that these rules can miss.

## Did the graph also help the model answer questions?

I tested that separately. ContractNLI gives you 17 claims to check against each NDA. I ran the full official test split of 123 agreements. Both systems used Qwen 2.5 3B, the same text, prompt and evidence budget. I kept the two highest-ranked passages and let graph retrieval bring in up to two linked passages in place of lower-ranked hits.

On [agreement 21](../benchmark/results/test/predictions.jsonl#L289-L290), both systems found a list item about records the recipient had to keep by law. The vector search missed the sentence introducing the list. Following an ITEM_OF link recovered that sentence, which explained that the listed copies were exempt. The answer changed from “not mentioned” to the correct “entailed”.

On [agreement 1](../benchmark/results/test/predictions.jsonl#L27-L28), I got the opposite result. A link brought in a broad definition and the model missed a notice requirement it had answered correctly before.

| Across 2,091 claims | Vector search | Vector search plus HydraDB |
| --- | ---: | ---: |
| Correct answers | 1,136 | 1,152 |
| Accuracy | 54.33% | 55.09% |
| Evidence recall | 75.60% | 77.49% |
| Citation recall | 28.64% | 28.49% |

The graph helped on 37 claims and hurt on 21. The 95% interval for the accuracy difference includes zero. Finding more evidence didn’t make the model better at citing it. That’s why the reader separates what the model cited from what a reviewer might want to follow up.

The current demo runs a newer reader. The [published test](../benchmark/REPORT.md) keeps the original model and predictions. I’d measure the value of the editing workflow separately by asking counsel to compare missed exceptions, citation errors and time to an acceptable handoff in a [supervised pilot](pilot.md).

The question I’d send counsel now is much more specific. If we drop the archive exception, which confidentiality duties should survive?

[Read the exported note](revision.md) · [Watch the narrated launch on X](https://x.com/rhllom/status/2132750565100966338) · [Reproduce the comparison](../README.md#reproduce-the-comparison)
