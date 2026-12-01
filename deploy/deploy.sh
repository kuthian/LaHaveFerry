#!/usr/bin/env bash
# Updates the production server to the latest main and restarts the app.
# Runs on the server, either by hand or from the GitHub Actions deploy job.
set -euo pipefail

cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"

git fetch --quiet origin main
git reset --hard origin/main

if [[ ! -d .venv ]]; then
  uv venv .venv
fi
uv pip install --quiet -p .venv/bin/python -r requirements.txt

(cd frontend && npm ci --no-audit --no-fund && npm run build)

sudo systemctl restart lahaveferry
# The app takes a second or two to start listening after the restart.
if ! curl -fs --retry 15 --retry-delay 1 --retry-all-errors -o /dev/null http://127.0.0.1:8008/api/status; then
  echo "The app did not answer on port 8008. Check: journalctl -u lahaveferry -n 50" >&2
  exit 1
fi
echo "Deployed $(git rev-parse --short HEAD)"
