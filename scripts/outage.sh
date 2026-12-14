#!/bin/sh
set -eu
export COMPOSE_PROJECT_NAME=clausetraceoutage BOLT_PORT=17687 BOLT_URI=bolt://127.0.0.1:17687
compose() { if command -v docker-compose >/dev/null; then docker-compose "$@"; else docker compose "$@"; fi; }
trap 'compose down' EXIT
compose up -d db
sleep 3
.venv/bin/python - <<'PY'
from graph import ingest
from cases import SAMPLES
import asyncio,uuid
print(asyncio.run(ingest(SAMPLES[0]['text'],'outage'+uuid.uuid4().hex)))
PY
compose stop db
.venv/bin/python - <<'PY'
from fastapi.testclient import TestClient
from app import app,SAMPLES,CHECKS
r=TestClient(app).post('/api/review',json={'text':SAMPLES[0]['text'],'claim':CHECKS[0][1]})
print(r.status_code,r.text)
assert r.status_code==503 and 'Graph unavailable' in r.text and 'label' not in r.text
r=TestClient(app).post('/api/impact',json={'before':SAMPLES[0]['text'],'after':SAMPLES[1]['text']})
print(r.status_code,r.text)
assert r.status_code==503 and "No impact report" in r.text and "affected" not in r.text
PY
