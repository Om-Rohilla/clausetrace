# ClauseTrace

Can we promise the customer that every copy will be deleted when the deal ends?

ClauseTrace helps deal teams check a promise against a non-disclosure agreement. Remove one records exception in a fictional NDA. Two references break, and a third section needs a second look. Follow the links, compare a proposed edit and prepare a question for counsel with the original wording.

[Open the research demo](https://sen-finally-over-lyric.trycloudflare.com/overview.html) · [Explore the comparison](https://sen-finally-over-lyric.trycloudflare.com/evaluation.html) · [Read the revision export](docs/revision.md)

The public link is a temporary Cloudflare Quick Tunnel. The host must stay awake and connected. If it expires, the local setup below runs the same app. Use only fictional or public English text. This is an evaluation tool for preparing a question for counsel.

![Review of the references left behind after removing Section 6](docs/missing.png)

**[Follow the change through HydraDB](docs/impact.md)** · Select **What changes without Section 6?** in the sample. Open Section 3 to see how an unchanged clause connects through Section 7. Run `make impact-proof` after database setup to remove that link and see the follow-up disappear.

## Try it

Start at `/overview.html` for the hackathon. The workspace remains at `/`, the report at `/evaluation.html` and a saved response at `/example.html`. [Recording walkthrough](docs/hackathon-demo.md).

![Agreement reader and linked evidence for the fictional Northstar NDA](docs/workspace.png)

1. Choose **Open sample review** for Northstar × Finch. Use the magnifier to find a phrase, or select the deletion rule in Section 2 and follow its exception to Section 6. Check the continuing duty in Section 7.
2. Expand **Compare passages**. The first check on this short agreement used three passages. The dense list would have left out the records clause. The separate follow-up is for the reviewer only.
3. Choose **What changes without Section 6?** Inspect both broken references and Section 3. **Preview reference edits** shows how the continuing duty changes. **Run check on copy** compares both versions. Choose **Prepare counsel note**, flag the finding, edit the question and export the Markdown handoff. It includes the source wording, offsets, document hash and unresolved issue.
4. Return to Northstar in the agreement selector. Choose **Run all 5 checks**. The summary reuses completed checks in the tab, then checks each remaining statement in turn. Open a row to read its evidence or download all five notes together. A pause preserves completed findings. Custom claims stay separate.
5. For your own change, select **Edit a copy**, change a numbered clause, then choose **Preview impact**. You can go back to the draft or check it as a new version.
6. Try another agreement or paste up to 12,000 characters. **New claim** accepts a declarative statement, such as “The Recipient must provide a signed certificate within ten days.”

For a second look at a short agreement, select **Check more passages** below the comparison. The wider check reads up to twelve passages. It keeps your first result, flags and notes. A disagreement changes the finding to **Needs review**. Both checks appear in the export. Agreements with more than twelve passages start at the wider limit automatically. The 640-token evidence cap still applies.

**How it works** explains each status. Press Tab on entry to skip to the finding. On a phone, tap a quote and use **Back to finding** to return. **Clear session** discards in-tab notes and resets the sample after confirmation.

![Five statements reviewed on the fictional sample](docs/summary.png)

## What changed on the official test split?

[Full report and raw predictions](benchmark/REPORT.md) · [Win and loss examples](benchmark/REPORT.md#what-actually-changed)

Graph expansion scored **55.09%** against **54.33%** dense over 2,091 paired cases. That is 16 more correct answers, or **+0.765 percentage points**. The agreement-level 95% interval touches zero. Evidence retrieval improved while citation recall fell slightly. This prototype still needs human review.

## Which reader runs in the demo?

The hosted workspace uses Qwen 3.5 9B. The original test above used Qwen 2.5 3B. On a **separate development check** with 136 claims from eight agreements, moving to the new reader and instructions increased graph accuracy from 53.68% to 77.94%. With 9B, dense scored 77.21%. Most of the gain came from the reader. It still missed half of the eight contradictions. [See the study, failed candidate and raw results](docs/reader-study.md). After setup and corpus download, run `make study-report` to check these results offline.

## What did the next experiments show?

[Following list introductions and qualifications](docs/scope-study.md) recovered every annotated span on 347 of 515 evidence-bearing development claims, versus 318 for dense. In a separate internal check on eight training agreements, the new traversal scored 104/136 against 105/136 dense. [Automatically rechecking inconclusive answers](docs/neutral-review.md) also reduced accuracy on the larger development group. Neither change shipped to the live reader. Run `make scope-report` after setup and corpus download to replay both studies offline. These experiments leave the original benchmark intact.

A [specialized NDA reader](docs/specialist.md) scored 60.47% with dense retrieval and 60.12% with narrow traversal on 850 development claims. It missed simple rule reversals, so it stays out of the app. A [separate graph experiment](docs/governing-clauses.md) recovered every annotated span on 349 of 515 development claims with evidence, compared with 318 for dense. That measures evidence coverage. Run `make specialist-report evidence-report` to check both studies offline.

With the current 9B prompt, [narrow traversal](docs/qwen-traversal.md) got 148/187 right versus 146/187 for dense on eleven previously studied development agreements. Its answers never cited an added passage. The small difference cannot establish that Qwen used the recovered language. A [separate pilot instruction](docs/connected-reading.md) regressed on both methods. Run `make reading-report traversal-report` to reproduce both analyses offline.

## Verify the headline result without a model

From a clone of this repository, review the [Stanford download terms](https://stanfordnlp.github.io/contract-nli/#download). If you agree, run the following with Python 3, Make, curl, shasum and unzip.

```sh
make corpus
make verify
```

This read-only check verifies the published predictions, protocol and test data by SHA-256. It counts correct answers, rejections, paired outcomes and mean latency directly from the predictions and Stanford annotations. It compares them with the report data and checks that the website uses the same scores. No Python packages, Docker or model downloads are needed. Use `make report` for the full analysis and `make eval` for new inference after setup.

## Run locally

Use Python 3.12, Docker with Compose, Ollama, curl, openssl, shasum and unzip. The verified host was an Apple M5 with 16 GB, Python 3.12.16, Ollama 0.40.5 and a Colima VM with three CPUs and 4 GB. On macOS, Homebrew's standalone docker-compose works too. Start Docker and Ollama first. Run these commands from the repository root.

```sh
git clone https://github.com/Om-Rohilla/clausetrace.git
cd clausetrace
make setup
make test
make up
```

The commands above use the original 3B reader. To match the demo, review the [model notices](docs/licenses.md) and use the following in place of `make up` after setup. The verified 9B build uses Ollama's Apple MLX runner. Other platforms may serve different weights for the same tag. The app checks the [studied digest](review_reader.py) and returns an error on mismatch. The default benchmark always uses 3B.

```sh
ollama pull qwen3.5:9b
CLAUSETRACE_READER=qwen make up
```

Visit [localhost on port 8030](http://127.0.0.1:8030/overview.html). The first setup downloads BGE and, if missing, the Ollama model. Review the [Qwen research terms](static/qwen-license.txt) first. No provider API key is required. The app and Bolt listener bind only to loopback. Keep .local/token private. Docker stores graph data in a named volume.

To exercise the UI from a second terminal, install the test browser with `.venv/bin/python -m playwright install chromium`, then run `make browser`. Outputs stay under output/playwright. The browser check reads back the exported file. Run `.venv/bin/python -m tests.presentation` for repeated headings, Unicode offsets, line endings, error states and homepage shortcuts. Use `.venv/bin/python -m tests.conflict` to test a disagreement with synthetic browser responses and no inference. Run `.venv/bin/python -m tests.layout` to exercise the recorded fictional response at seven viewport sizes without a running service. Its timings are automated and do not measure how fast a person understands an agreement.

For the accessibility smoke test, install the test browser as above and use the following with the app running. This checks keyboard navigation and runs selected axe-core WCAG A/AA rules in Chromium across thirteen UI states. Real screen reader and usability testing are still needed.

```sh
npm install --prefix .local/qa --ignore-scripts --no-fund --no-audit axe-core@4.10.3
make accessibility
make impact-browser   # 9B demo, graph trace and export
```

## Reproduce the comparison

Read the [ContractNLI download terms](https://stanfordnlp.github.io/contract-nli/#download) before using the data. If you agree, run the following with the services available.

```sh
make corpus       # checks the official ZIP before extracting JSON
make db           # unnecessary if make up is already running
make smoke        # ingest, reconnect and answer a development probe
make leakage      # eight live development calls with scrambled annotations
make outage       # separate test database on 17687, stopped on purpose
make eval-dev     # 255 fresh development calls
make eval         # 4,182 fresh test calls
make report       # replay the committed results, no inference
```

The read-only results view loads only aggregated metrics. Regenerate its data with `.venv/bin/python scripts/publish_report.py` after auditing the published ledger.

See the [evaluation protocol and results](benchmark/REPORT.md) for hashes, limits, sample size and interpretation. Use `make report RUN=runs/test-<id>` to score your own directory. A run writes a manifest before predictions. After interruption, ensure the old worker has stopped, then use `RESUME=test-<id> make eval` with the directory name alone. Only exact manifest matches resume. Completed attempts, including errors, remain in the ledger. Never run two writers on the same directory. A fresh run always creates a new directory.

## How it works

- [graph.py](graph.py) keeps original character offsets and creates a fresh namespace for each ingestion. A custom deterministic SelfGraph extractor runs inside insert.text. It recognizes numbered references, certain explicit definitions, retention exceptions, survival references, qualifications and list introductions. SelfGraph materializes the typed relations in HydraDB over Bolt. See the [reconnection proof](docs/proof.md).
- [impact.py](impact.py) compares two graphs read back from HydraDB. It traces connected sections and separately checks references to missing section numbers. [Trace details and control](docs/impact.md).
- [engine.py](engine.py) ranks BGE embeddings by cosine within one NDA. The graph arm queries persisted relationships from the same seeds and admits at most two linked passages. Both arms send only original passages and the original claim to Qwen. A shared verifier restricts citations to supplied IDs and checks the original text.
- [app.py](app.py) serves the reader and the API. Interactive checks start with up to three excerpts on short agreements and twelve on longer ones. The benchmark uses twelve, selected on development. The UI distinguishes model citations from linked passages and follow-up evidence. The UI's conflict warnings and supplemental survival lookup never enter the benchmark.
- [benchmark/](benchmark/) keeps labels inside the offline scoring and audit paths. The benchmark measures contract inference, not legal safety, purchasing intent or time saved.

## Operating limits

This prototype cannot reliably resolve complex numbering, distant definitions, implicit exceptions, every party alias or conflicting amendments. The extractor can miss or misclassify links. A valid source range does not establish that a conclusion is correct. A neutral result means the inspected passages were inconclusive. Check the full agreement with counsel.

The public demo transits Cloudflare. Inference runs on the host. Review requests have a 60 KB body limit, a 180-passage limit, a two-request concurrency ceiling and a 24-per-minute rate limit per observed client address. A tunnel can share this limit across visitors. No accounts, uploads or document archive. The app requests deletion of each temporary namespace after use. Failed cleanup, database history and model memory may retain data. Notes stay in the open tab until exported. Never send confidential material.

[Deployment checklist](docs/deploy.md) · [Buyer pilot](docs/pilot.md) · [MIT license](LICENSE) · [Third-party terms](docs/licenses.md)
