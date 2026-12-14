PY=.venv/bin/python
COMPOSE=$(shell command -v docker-compose >/dev/null && echo docker-compose || echo docker compose)
.PHONY: setup db up test smoke eval-dev eval report
setup:
	python3.12 -m venv .venv
	$(PY) -m pip install -r requirements.txt
	sh scripts/assets.sh
	ollama show qwen2.5:3b >/dev/null || ollama pull qwen2.5:3b
db:
	$(COMPOSE) up -d db
up: db
	$(PY) -m uvicorn app:app --host 127.0.0.1 --port 8030 --no-access-log --no-proxy-headers --no-server-header
test:
	$(PY) -m pytest -q
smoke:
	$(PY) -m tests.smoke
eval-dev:
	$(PY) -m benchmark.run dev
eval:
	$(PY) -m benchmark.run test
report:
	$(PY) -m benchmark.audit $(RUN)

corpus:
	sh scripts/corpus.sh

outage:
	sh scripts/outage.sh

browser:
	$(PY) -m tests.browser

leakage:
	$(PY) -m tests.leakage

.PHONY: verify
verify:
	python3 scripts/verify_release.py

.PHONY: accessibility
accessibility:
	$(PY) -m tests.accessibility

.PHONY: study-report
study-report:
	$(PY) -m benchmark.study_release

.PHONY: scope-report
scope-report:
	$(PY) -m benchmark.scope.audit benchmark/scope/records
	$(PY) -m benchmark.scope.context_report benchmark/scope/records/pairs
	$(PY) -m benchmark.scope.impact | cmp - benchmark/scope/records/impact.json
	$(PY) -m benchmark.scope.stability
	$(PY) -m benchmark.scope.neutral_report benchmark/scope/records/neutral-pilot
	$(PY) -m benchmark.scope.neutral_report benchmark/scope/records/neutral-confirmation

.PHONY: specialist-report
specialist-report:
	$(PY) -m benchmark.specialist.score check benchmark/specialist/records
	$(PY) -m benchmark.specialist.sensitivity check benchmark/specialist/records/safety
	$(PY) -m benchmark.specialist.audit check

.PHONY: evidence-report
evidence-report:
	$(PY) -m benchmark.specialist.evidence check benchmark/specialist/records/evidence.json
	$(PY) -m benchmark.specialist.supplement check benchmark/specialist/records/supplement.json

.PHONY: reading-report
reading-report:
	$(PY) -m experiments.reading_score pilot experiments/records/connected-pilot check

.PHONY: traversal-report
traversal-report:
	$(PY) -m experiments.traversal_score experiments/records/qwen-traversal check

.PHONY: impact-browser
impact-browser:
	$(PY) -m tests.impact_browser

.PHONY: impact-proof
impact-proof:
	$(PY) -m tests.impact_proof

.PHONY: check-release
check-release:
	python3 -m unittest tests.test_integrity
	python3 -m scripts.check_release

.PHONY: graph-demo
graph-demo:
	python3.12 -m venv .venv
	$(PY) -m pip install -c requirements.txt selfgraph neo4j
	sh scripts/token.sh
	$(MAKE) db
	$(PY) -m scripts.wait_for_graph
	$(MAKE) impact-proof
