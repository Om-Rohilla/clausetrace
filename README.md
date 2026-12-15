# ClauseTrace

**What else changes when you delete one clause from an NDA?**

A customer wants every copy of their data deleted. The agreement lets the recipient keep one encrypted archive. Strike that exception and two references break. An unchanged confidentiality clause also needs review. ClauseTrace shows the path to it and gives you the exact wording to take to counsel.

[Open the live demo](https://disciplines-immigration-cassette-isaac.trycloudflare.com/overview.html) · [Download the 65-second tour](https://github.com/Om-Rohilla/clausetrace/releases/download/v1.0.0/ClauseTrace-demo.mp4) · [Read the example handoff](docs/revision.md) · [Inspect the benchmark](benchmark/REPORT.md)

Use fictional or public English text only. The demo runs through a temporary Cloudflare tunnel. The [illustrated walkthrough](docs/hackathon-demo.md) and local checks below work independently of that host.

![Deleting Section 6 leaves two broken references and brings Section 3 into review](docs/missing.png)

[Read the story on X](https://x.com/rhllom/status/2132754395523936363) · [Read the engineering blog](docs/why-section-three.md) · [Watch the narrated launch on X](https://x.com/rhllom/status/2132750565100966338) · [Download the captioned video with audio](https://github.com/Om-Rohilla/clausetrace/releases/download/v1.0.0/ClauseTrace-Launch-Narrated.mp4)

## Try it

1. Choose **Open sample review**. Read Section 2’s deletion rule and the Section 6 exception. **Compare passages** shows how following a link brought the exception into the model’s reading window.
2. Choose **What changes without Section 6?** Sections 2 and 7 still mention the deleted text. Select **Section 3**. Section 7 connects it to Section 6, even though Section 3 was never edited.
3. Select **Preview reference edits**. The dangling references disappear. Does the new Section 7 extend confidentiality beyond the archived copy? Choose **Run check on copy**, then **Prepare counsel note** to flag that question and export both versions’ evidence.

[Full reader guide](docs/guide.md) · [How the graph works](docs/architecture.md) · [What a pilot would measure](docs/pilot.md)

## Reproduce the graph result without a language model

With Python 3.12, Make, OpenSSL and Docker Compose installed and Docker running, start in a fresh clone.

```sh
git clone https://github.com/Om-Rohilla/clausetrace.git
cd clausetrace
make graph-demo
```

SelfGraph extracts links and writes each version to HydraDB. A new connection reads them back. A text scan finds the broken references. Traversing the stored links finds **Section 6 ← Section 7 → Section 3**. The test removes the Section 7 → Section 3 link from both versions and repeats the deletion. Section 3 drops out. Both broken references remain.

[Inspect the control](docs/impact.md) · [See the database query](docs/proof.md) · [Run the full app](#run-locally)

## What changed on the official test split?

The separate ContractNLI experiment checks claims against 123 agreements with the same Qwen 2.5 3B reader on both sides.

| Measure | Dense retrieval | Dense + HydraDB links |
| --- | ---: | ---: |
| Correct out of 2,091 | 1,136 | 1,152 |
| Accuracy | 54.33% | 55.09% |
| Evidence retrieved, recall | 75.60% | 77.49% |
| Evidence cited, recall | 28.64% | 28.49% |

Graph expansion helped on 37 claims and hurt on 21. The remaining 2,033 tied. The net gain was **16 correct answers (+0.765 percentage points)**. The agreement-level 95% interval includes zero. Citation recall fell slightly. This experiment measures claim classification. The quality of change reviews still needs human evaluation.

[Full report and predictions](benchmark/REPORT.md) · [One win and one loss](benchmark/REPORT.md#what-actually-changed) · [Interactive results](https://disciplines-immigration-cassette-isaac.trycloudflare.com/evaluation.html)

## Which reader runs in the demo?

The hosted workspace uses Qwen 3.5 9B. The original test above used Qwen 2.5 3B. On a **separate development check** with 136 claims from eight agreements, moving to the new reader and instructions increased graph accuracy from 53.68% to 77.94%. With 9B, dense scored 77.21%. Most of the gain came from the reader. It still missed half of the eight contradictions. [See the study, failed candidate and raw results](docs/reader-study.md). After setup and corpus download, run `make study-report` to check these results offline.

<details>
<summary>Development studies, unsuccessful approaches and replay commands</summary>

[Following list introductions and qualifications](docs/scope-study.md) recovered every annotated span on 347 of 515 evidence-bearing development claims, versus 318 for dense. In a separate internal check on eight training agreements, the new traversal scored 104/136 against 105/136 dense. [Automatically rechecking inconclusive answers](docs/neutral-review.md) also reduced accuracy on the larger development group. Neither change shipped to the live reader. Run `make scope-report` after setup and corpus download to replay both studies offline. These experiments leave the original benchmark intact.

A [specialized NDA reader](docs/specialist.md) scored 60.47% with dense retrieval and 60.12% with narrow traversal on 850 development claims. It missed simple rule reversals, so it stays out of the app. A [separate graph experiment](docs/governing-clauses.md) recovered every annotated span on 349 of 515 development claims with evidence, compared with 318 for dense. That measures evidence coverage. Run `make specialist-report evidence-report` to check both studies offline.

With the current 9B prompt, [narrow traversal](docs/qwen-traversal.md) got 148/187 right versus 146/187 for dense on eleven previously studied development agreements. Its answers never cited an added passage. The small difference cannot establish that Qwen used the recovered language. A [separate pilot instruction](docs/connected-reading.md) regressed on both methods. Run `make reading-report traversal-report` to reproduce both analyses offline.

</details>

## Verify the headline result without a model

Run `make check-release` from a fresh clone with Python 3 and Make. It works offline and checks the frozen source files, prediction and report hashes, 2,091 matched inputs, website data and linked local files. The manual **Release integrity** workflow runs the same command on GitHub.

To recount the scores, you also need the original annotations.

Review the [Stanford download terms](https://stanfordnlp.github.io/contract-nli/#download). If you agree, run the following with Python 3, Make, curl, shasum and unzip.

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

[Architecture, API boundaries and failure handling](docs/architecture.md)

- [graph.py](graph.py) keeps original character offsets and creates a fresh namespace for each ingestion. A custom deterministic SelfGraph extractor runs inside insert.text. It recognizes numbered references, certain explicit definitions, retention exceptions, survival references, qualifications and list introductions. SelfGraph materializes the typed relations in HydraDB over Bolt. See the [reconnection proof](docs/proof.md).
- [impact.py](impact.py) compares two graphs read back from HydraDB. It traces connected sections and separately checks references to missing section numbers. [Trace details and control](docs/impact.md).
- [engine.py](engine.py) ranks BGE embeddings by cosine within one NDA. The graph arm queries persisted relationships from the same seeds and admits at most two linked passages. Both arms send only original passages and the original claim to Qwen. A shared verifier restricts citations to supplied IDs and checks the original text.
- [app.py](app.py) serves the reader and the API. Interactive checks start with up to three excerpts on short agreements and twelve on longer ones. The benchmark uses twelve, selected on development. The UI distinguishes model citations from linked passages and follow-up evidence. The UI's conflict warnings and supplemental survival lookup never enter the benchmark.
- [benchmark/](benchmark/) keeps labels inside the offline scoring and audit paths. The benchmark measures contract inference, not legal safety, purchasing intent or time saved.

## Operating limits

This prototype cannot reliably resolve complex numbering, distant definitions, implicit exceptions, every party alias or conflicting amendments. The extractor can miss or misclassify links. A valid source range does not establish that a conclusion is correct. A neutral result means the inspected passages were inconclusive. Check the full agreement with counsel.

The public demo transits Cloudflare. Inference runs on the host. Review requests have a 60 KB body limit, a 180-passage limit, a two-request concurrency ceiling and a 24-per-minute rate limit per observed client address. A tunnel can share this limit across visitors. No accounts, uploads or document archive. The app requests deletion of each temporary namespace after use. Failed cleanup, database history and model memory may retain data. Notes stay in the open tab until exported. Never send confidential material.

[Deployment checklist](docs/deploy.md) · [Buyer pilot](docs/pilot.md) · [MIT license](LICENSE) · [Third-party terms](docs/licenses.md)
