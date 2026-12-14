# Reading conditions with Qwen 3.5 9B

This exploratory comparison uses previously reviewed development agreements. It cannot replace the official study. No new test calls, edits to published ledgers or model tuning on test results. The live app keeps the current reader.

## Decision before inference

Use the earlier Qwen pilot's first three complete development agreements (51 claims per method). Reuse the exact twelve-passage, 640-token retrieval traces from the real dense and HydraDB runs. Keep every original hypothesis, including silence. Keep identical model digest, output format, validation, settings and selection budget for both methods. Expose only the text and neutral passage IDs. No graph labels, annotations or existing verdicts in the prompt.

The intervention is a reading instruction and layout. Show consecutive source passages together and separate gaps. Ask for both the governing rule and its qualifier when both control the claim. Include examples about fictional delivery restrictions to illustrate permission, exceptions and silence. Apply the same procedure to dense. Alternate the first method and share byte-identical requests within each pair so inference variation cannot create gains when traversal did nothing. Record fresh inference time only, never end-to-end latency. One attempt, no repair. Invalid decisions count as wrong.

Report exact three-class accuracy, confusion, macro F1, evidence and citation recall, wins, losses, ties, changes on improved evidence and agreement-resampled intervals (5,000 draws, seed 42). A 90% pilot needs 46/51. Require at least the previous 41/51 dense and 42/51 graph, a positive graph difference and at least one improvement in correct count or graph citation recall over the corresponding earlier reader before continuing to the same eight confirmation agreements. If the screen fails, stop this candidate. No promotion from a development study alone.
