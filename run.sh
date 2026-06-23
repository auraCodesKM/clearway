#!/usr/bin/env bash
# Clearway — one command to rule them all.
#   ./run.sh         start API (:8000) + UI (:5173)
#   ./run.sh build   rebuild all pipeline artifacts from the raw CSV
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

if [ "${1:-}" = "build" ]; then
  echo "▸ Rebuilding pipeline artifacts from raw data…"
  for s in ingest hotspots network impact streets; do
    echo "  → pipeline.$s"
    .venv/bin/python -m pipeline."$s"
  done
  echo "✓ artifacts/ rebuilt"
  exit 0
fi

# free stale servers from previous runs
lsof -ti:8000 | xargs kill -9 2>/dev/null || true
lsof -ti:5173 | xargs kill -9 2>/dev/null || true

.venv/bin/python -m uvicorn api.main:app --port 8000 --log-level warning &
BACK=$!
trap 'kill $BACK 2>/dev/null || true' EXIT INT TERM
echo "▸ API  http://localhost:8000  (pid $BACK)"
echo "▸ UI   http://localhost:5173"
npm run dev --prefix frontend
