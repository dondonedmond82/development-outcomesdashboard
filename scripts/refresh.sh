#!/usr/bin/env bash
# Refresh the database from the World Bank API. Use this from cron or a task scheduler.
# Falls back to sample data if the API cannot be reached, so the dashboard keeps working.
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-.venv/bin/python}"
[ -x "$PYTHON" ] || PYTHON=python3
mkdir -p logs
"$PYTHON" -m pipeline.run --fallback-to-sample >> logs/refresh.log 2>&1
