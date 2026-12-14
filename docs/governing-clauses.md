# Does a list item need its governing clause?

A clause like “(b) employees with a need to know” is ambiguous in isolation. The sentence introducing the list may say that disclosure is allowed, required or prohibited. The [earlier traversal](scope-study.md) followed a range of relations from the first three seeds. Sometimes a definition replaced the text needed to interpret a lower-ranked item.

This retrieval experiment is separate from all answer scores. We inspected relation counts and additional evidence on the first 20 of the 50 existing development probe agreements. Of 32 forward item links from a top-three seed to a missing heading on evidence-bearing claims, 15 reached an additional annotated span. From the lower seeds it was 23 of 107. For forward definition links it was only 5 of 287 across both groups. Counts are per edge and can repeat the same heading.

## Decision before replay

Using the same actual HydraDB links, compare two policies on those first 20 agreements. Both search forward from every retrieved list item to its introduction. Prefer earlier seeds. Also follow continuations in either direction and explicit exception links from the first three seeds. The second policy adds explicit forward references and qualifications near the top. Protect the first two seeds and both link endpoints. Add at most two passages and displace at most two, with the same twelve passages and 640 token cap. With no links, output must be identical to dense. No added document text or answers.

Select by number of completely recovered claims, then mean evidence recall, then prefer the simpler policy. Compare that choice against dense, the original graph, positional neighbors and narrow on the remaining 30 agreements. These documents were already used in previous development work. Report both groups and combined results. Keep every evidence-bearing claim, including those with no match. Resample whole agreements 5,000 times with seed 42. These are exploratory evidence measures only. No modification to the live app, official benchmark or specialist protocol.

## Observed results

Both variants recovered all evidence on 143/205 calibration claims with 80.44% mean recall. The simpler policy won the tie. On the next 30 agreements, it recovered 197/310 complete cases versus 188 for dense and 205 for narrow. Mean recall was 75.17%, 74.18% and 76.42% respectively. The gain over dense in mean recall had an agreement bootstrap interval of −0.51 to +2.84 percentage points.

| All 515 evidence-bearing claims | All spans recovered | No spans recovered | Mean recall |
|---|---:|---:|---:|
| Dense | 318 | 58 | 75.49% |
| Neighbor | 316 | 66 | 74.11% |
| Original graph | 337 | 52 | 77.61% |
| Narrow | 347 | 55 | 78.11% |
| Governing clause | 340 | 61 | 77.27% |

The list policy recovered 34 spans and lost 10 against dense. Following a heading can cost a useful passage even when the edge is real. Standalone list traversal is weaker than narrow. [Detailed changes](../benchmark/specialist/records/evidence.json) give document ID, claim ID, recovered span IDs and lost span IDs. Run `make evidence-report` after setup and corpus download.

## One further development check

Keep narrow's accepted links. Use any remaining allowance of the two replacements for a missing list introduction from a surviving seed. Preserve narrow's additions, their origins and the top three dense passages still present. Never displace more than two dense passages overall. This is a post hoc exploration across the same 50 agreements. Compare with narrow as well as dense and disclose all losses. Any benefit requires independent replication.

The supplement changed 62 of 850 retrievals. On the 515 evidence-bearing claims it completed 349 versus 318 for dense, a difference of **6.02 percentage points** (descriptive agreement interval 3.28 to 9.11). It recovered 46 individual spans and displaced 20 compared with dense. Mean evidence recall was 77.99% versus 75.49% for dense.

Against narrow the improvement was two complete cases, with a difference interval of −0.59 to +1.56 points. The supplement found six additional spans and lost five, missed all evidence in 58 cases versus 55, and reduced mean recall by 0.12 points. Keep narrow as the research reference. No new answer accuracy claim follows from this analysis. [Additional links and all changed evidence](../benchmark/specialist/records/supplement.json).
