#!/usr/bin/env bash
# Unattended build from a terminal: tools/claude/run.sh [@@PROJECT_KEY@@-<n>]   (no ticket = the approved queue)
# Keeps a Mac awake for the run and logs to Logs/build/. Spending limit: BUILD_BUDGET_USD, default 25.
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

ticket="${1:-}"
if [[ -n "$ticket" && ! "$ticket" =~ ^@@PROJECT_KEY@@-[0-9]+$ ]]; then
  echo "usage: tools/claude/run.sh [@@PROJECT_KEY@@-<n>]" >&2
  exit 64
fi
if [[ "$(git branch --show-current)" != "@@WORKING_BRANCH@@" ]]; then
  echo "run: not on @@WORKING_BRANCH@@, refusing to run" >&2
  exit 1
fi

mkdir -p Logs/build
log="Logs/build/$(date +%Y%m%d-%H%M%S)-${ticket:-queue}.log"
awake=()
if command -v caffeinate >/dev/null; then awake=(caffeinate -i); fi

${awake[@]+"${awake[@]}"} claude -p "/build $ticket" \
  --permission-mode auto \
  --max-budget-usd "${BUILD_BUDGET_USD:-25}" \
  --output-format text 2>&1 | tee "$log"
