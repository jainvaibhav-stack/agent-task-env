#!/usr/bin/env bash
# Run the oracle pass over the two contributed tasks in this repo.
# Usage: bench/run-contrib.sh [extra harbor flags]
# Needs DAYTONA_API_KEY in the environment (or any other --env the caller passes)
# and harbor installed: uv tool install "harbor[daytona]"
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

# Harbor runs a directory of task directories, so stage the two tasks as one.
cp -r "$REPO/contrib/terminal-bench/escalation-policy-audit" "$STAGE/"
cp -r "$REPO/contrib/terminal-bench/score-provenance-audit" "$STAGE/"

exec harbor run -p "$STAGE" -a oracle -k 1 -n 2 --env daytona \
    --environment-build-timeout-multiplier 8 "$@"
