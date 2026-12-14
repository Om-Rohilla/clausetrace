# Reading conditions with Qwen 3.5 9B

This exploratory comparison uses previously reviewed development agreements. It cannot replace the official study. No new test calls, edits to published ledgers or model tuning on test results. The live app keeps the current reader.

## Decision before inference

Use the earlier Qwen pilot's first three complete development agreements (51 claims per method). Reuse the exact twelve-passage, 640-token retrieval traces from the real dense and HydraDB runs. Keep every original hypothesis, including silence. Keep identical model digest, output format, validation, settings and selection budget for both methods. Expose only the text and neutral passage IDs. No graph labels, annotations or existing verdicts in the prompt.

The intervention is a reading instruction and layout. Show consecutive source passages together and separate gaps. Ask for both the governing rule and its qualifier when both control the claim. Include examples about fictional delivery restrictions to illustrate permission, exceptions and silence. Apply the same procedure to dense. Alternate the first method and share byte-identical requests within each pair so inference variation cannot create gains when traversal did nothing. Record fresh inference time only, never end-to-end latency. One attempt, no repair. Invalid decisions count as wrong.

Report exact three-class accuracy, confusion, macro F1, evidence and citation recall, wins, losses, ties, changes on improved evidence and agreement-resampled intervals (5,000 draws, seed 42). A 90% pilot needs 46/51. Require at least the previous 41/51 dense and 42/51 graph, a positive graph difference and at least one improvement in correct count or graph citation recall over the corresponding earlier reader before continuing to the same eight confirmation agreements. If the screen fails, stop this candidate. No promotion from a development study alone.

## Reproduce

After the README setup and `make corpus`, run the following to obtain new local development decisions with the verified 9B revision. The local Ollama service must be running. The program rejects an unexpected model digest, calls only loopback and never opens a test corpus. A completed run cannot be restarted in place. To resume an interrupted run after its writer has stopped, repeat the first command with the same output directory.

```sh
.venv/bin/python -m experiments.reading pilot runs/connected-pilot
.venv/bin/python -m experiments.reading_score pilot runs/connected-pilot write
```

A blank line in the prompt denotes a gap in source order. Original wording and passage IDs are retained. Neither method sees an earlier answer. Every decision is revalidated using the original label and citation checks. Evidence recall and citation recall are averaged over claims that have supporting spans. A recovered span is counted as cited only if the graph answer's cited text covers at least half of it and the dense input did not meet that threshold. Coverage does not imply a correct interpretation.

Saved records contain source identifiers, input hashes, token counts, validated model responses and timing. They omit contract text. A shared response has no incremental inference tokens or time. Costs are local CPU/GPU time and electricity, unpriced. Model API charges were zero. Other local work can affect elapsed time. This is a reading experiment on saved retrievals. It does not measure live latency, ingestion or indexing. Published scores and website claims remain tied to the original run.

## Pilot result

| 51 claims per method | Dense | Graph |
|---|---:|---:|
| Correct | 40 | 41 |
| Accuracy | 78.43% | 80.39% |
| Macro F1 | .6901 | .7041 |
| Retrieved evidence recall | 78.52% | 82.69% |
| Cited evidence recall | 54.44% | 53.98% |

The graph won once, lost zero times and tied 50 times (+1.96 percentage points, descriptive 95% interval 0 to +5.88 points from only three agreements). Of 14 different requests, three had better evidence coverage. On agreement 3, claim nda-12, the graph recovered span 25 and the answer changed from NotMentioned to Entailment. The model did not cite the newly recovered span in any of the three cases. Changing a passage changed a decision, but direct reliance on the recovered language is unproven.

We made 65 local calls for 102 decisions with no invalid outputs. The fresh calls took 276.95 seconds in total with 68,818 input tokens and 1,023 output tokens. Both methods fell one correct answer short of the existing 9B reader. Citation recall also fell. Reject this instruction and skip confirmation. [Full results](../experiments/records/connected-pilot/report.json) can be audited with `make reading-report`.
