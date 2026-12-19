#!/usr/bin/env bash
# Set up the venv (first run) and run the daily pipeline.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "Creating venv..."
  python3 -m venv .venv
  ./.venv/bin/pip install -q --upgrade pip
  ./.venv/bin/pip install -q -r requirements.txt
fi

# Load .env if present (export all vars)
if [ -f .env ]; then
  set -a; . ./.env; set +a
fi

exec ./.venv/bin/python -m pipeline.run
