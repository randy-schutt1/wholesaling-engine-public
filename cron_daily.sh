#!/usr/bin/env bash
# Entry point for the nightly launchd job. Thin wrapper so launchd/cron only needs
# one command to reference; keeps start.sh as the single source of truth for
# venv setup + .env loading.
set -euo pipefail
cd "$(dirname "$0")"
exec ./start.sh
