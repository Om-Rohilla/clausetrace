# Dependency and data notices

The MIT license at the project root covers original ClauseTrace software. Dependencies, data, weights and container images retain their own terms. The repository does not distribute the models, the dataset or a database image.

- [ContractNLI](https://stanfordnlp.github.io/contract-nli/) by Yuta Koreeda and Christopher D. Manning (2021), Hitachi America, Ltd. See [the paper](https://aclanthology.org/2021.findings-emnlp.164/) and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The software segments text, extracts links and scores hypotheses. Derived results contain identifiers, offsets, predictions and aggregates. The included sample agreements are fictional.
- [Qwen2.5 3B Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE) runs locally through Ollama. Its research license limits this configuration to non-commercial evaluation. See the [license](../static/qwen-license.txt) and [notice](../static/Notice.txt). Obtain commercial rights or replace the model and re-evaluate before commercial use.
- [HydraDB](https://github.com/hydra-db/hydradb) uses Elastic License 2.0. It runs as a private database. The app does not offer database access as a service.
- [SelfGraph](https://github.com/hydra-db/selfgraph) uses Apache 2.0. Its supported extractor interface hosts this project's deterministic clause rules. [BGE small en v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) is the embedding model.
- The exact Python dependencies are in [requirements.txt](../requirements.txt). Inspect installed package metadata and license files for each dependency. Primary service dependencies include FastAPI and Pydantic (MIT), Uvicorn and HTTPX (BSD), ONNX Runtime (MIT), NumPy (BSD and bundled notices), the Neo4j Python driver (Apache and Python licenses) and Playwright (Apache 2.0).
- The [development study](reader-study.md) also evaluates [Gemma 3 4B](https://huggingface.co/google/gemma-3-4b-it) under the [Gemma terms](https://ai.google.dev/gemma/terms) and [Qwen 3.5 9B](https://huggingface.co/Qwen/Qwen3.5-9B) under Apache 2.0. Model digests and local runner versions appear in each study manifest.

## Self-hosted interface assets

[Inter Variable](../static/fonts/inter-LICENSE.txt) and [Source Serif 4 Variable](../static/fonts/source-serif-4-LICENSE.txt) use the SIL Open Font License. The Latin normal weight files come from Fontsource Variable 5.3.2. [Phosphor Regular](../static/phosphor-LICENSE.txt) icons come from @phosphor-icons/core 2.1.1, assembled into a local SVG sprite. The document mark and folder are original SVG artwork. The recorded example contains a real review of the bundled fictional agreement.
