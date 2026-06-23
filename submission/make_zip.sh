#!/usr/bin/env bash
# Build the submittable source zip (excludes node_modules, .venv, the 220MB OSM
# graph, the 109MB provided CSV, and scratch). Keeps small artifacts so it runs.
set -e
cd "$(dirname "$0")/.."
OUT=submission/clearway_source.zip
rm -f "$OUT"
zip -rq "$OUT" . \
  -x '.git/*' '.venv/*' 'node_modules/*' 'frontend/node_modules/*' \
     'frontend/dist/*' 'frontend/shots/*' '*/__pycache__/*' '__pycache__/*' '*.pyc' \
     'artifacts/blr_drive.graphml' 'cache/*' 'data/*' \
     'submission/slide-*.png' 'submission/clearway_source.zip' \
     '.DS_Store' '*/.DS_Store' 'frontend/.env'
echo "built $OUT"
du -h "$OUT"
