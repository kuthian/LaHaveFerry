#!/usr/bin/env bash
# Development servers with live reload. Open http://localhost:5173.
# uvicorn serves the API on port 8008 and restarts when Python files change.
# Vite serves the web app on port 5173, updates the page as you edit, and
# forwards /api to uvicorn. Ctrl+C stops both.
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v npm >/dev/null 2>&1; then
  echo "npm is required to run the web app." >&2
  exit 1
fi

if [[ ! -d .venv ]]; then
  uv venv .venv
fi
uv pip install --quiet -p .venv/bin/python -r requirements-dev.txt
(cd frontend && npm install --no-audit --no-fund)

trap 'kill 0' EXIT

.venv/bin/uvicorn app.main:app --reload --reload-dir app --port 8008 &
(cd frontend && npm run dev -- "$@") &
wait
