#!/usr/bin/env bash
# Run the free oracle pass over the fixed slice in slice-15.json.
# Usage: bench/run-oracle.sh <path-to-terminal-bench-tasks-at-v4.1.0> [extra harbor flags]
# Needs DAYTONA_API_KEY in the environment and harbor installed: uv tool install "harbor[daytona]"
set -euo pipefail

TASKS_DIR="${1:?path to the terminal-bench tasks directory at v4.1.0}"
shift || true
MANIFEST="$(cd "$(dirname "$0")" && pwd)/slice-15.json"

mapfile -t NAMES < <(python3 - "$MANIFEST" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
for task in m["tasks"]:
    print(task["name"])
PY
)

ARGS=()
for name in "${NAMES[@]}"; do
    ARGS+=(-i "$name")
done

exec harbor run -p "$TASKS_DIR" -a oracle -k 1 -n 2 --env daytona "${ARGS[@]}" "$@"
