#!/usr/bin/env python3
"""Turn a harbor job directory into the results file this repo keeps.

Usage: bench/summarise.py <job-dir> [--status partial|complete] [--label NAME]
Prints JSON to stdout; redirect it into bench/results/.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("job_dir")
    parser.add_argument("--status", default="partial")
    parser.add_argument("--label", default="oracle-pass")
    args = parser.parse_args()

    job = Path(args.job_dir)
    summary = json.loads((job / "result.json").read_text())
    trials = []
    for child in sorted(job.iterdir()):
        result = child / "result.json"
        if not child.is_dir() or not result.exists():
            continue
        row = json.loads(result.read_text())
        rewards = (row.get("verifier_result") or {}).get("rewards") or {}
        exception = row.get("exception_info") or {}
        trials.append({
            "task": (row.get("task_name") or "").split("/")[-1],
            "trial": row.get("trial_name"),
            "reward": rewards.get("reward"),
            "resolved": bool(rewards.get("reward") == 1.0 and row.get("reward_valid")),
            "error": exception.get("exception_type"),
            "error_message": (exception.get("exception_message") or "").splitlines()[0][:300] if exception else None,
            "started_at": row.get("started_at"),
            "finished_at": row.get("finished_at"),
        })
    stats = summary.get("stats", {})
    print(json.dumps({
        "run": args.label,
        "job_dir": job.name,
        "job_id": summary.get("id"),
        "status": args.status,
        "finished_at": summary.get("finished_at"),
        "counts": {k: v for k, v in stats.items() if k.startswith("n_")},
        "trials": trials,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
