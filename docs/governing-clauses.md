# Does a list item need its governing clause?

A clause like “(b) employees with a need to know” is ambiguous in isolation. The sentence introducing the list may say that disclosure is allowed, required or prohibited. The [earlier traversal](scope-study.md) followed a range of relations from the first three seeds. Sometimes a definition replaced the text needed to interpret a lower-ranked item.

This retrieval experiment is separate from all answer scores. We inspected relation counts and additional evidence on the first 20 of the 50 existing development probe agreements. Of 32 forward item links from a top-three seed to a missing heading on evidence-bearing claims, 15 reached an additional annotated span. From the lower seeds it was 23 of 107. For forward definition links it was only 5 of 287 across both groups. Counts are per edge and can repeat the same heading.

## Decision before replay

Using the same actual HydraDB links, compare two policies on those first 20 agreements. Both search forward from every retrieved list item to its introduction. Prefer earlier seeds. Also follow continuations in either direction and explicit exception links from the first three seeds. The second policy adds explicit forward references and qualifications near the top. Protect the first two seeds and both link endpoints. Add at most two passages and displace at most two, with the same twelve passages and 640 token cap. With no links, output must be identical to dense. No added document text or answers.

Select by number of completely recovered claims, then mean evidence recall, then prefer the simpler policy. Compare that choice against dense, the original graph, positional neighbors and narrow on the remaining 30 agreements. These documents were already used in previous development work. Report both groups and combined results. Keep every evidence-bearing claim, including those with no match. Resample whole agreements 5,000 times with seed 42. These are exploratory evidence measures only. No modification to the live app, official benchmark or specialist protocol.
