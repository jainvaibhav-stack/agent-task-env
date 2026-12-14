#!/usr/bin/env python3
"""Score a round of run files against the leaderboard scoring policy v1.4."""
from __future__ import annotations

import argparse
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

COVERAGE_FLOOR = Decimal("0.90")
PLACES = Decimal("0.0001")


def q(value: Decimal) -> Decimal:
    return value.quantize(PLACES, rounding=ROUND_HALF_UP)


def load_run(path: Path) -> dict[str, dict]:
    kept: dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        item = json.loads(line)
        kept[str(item["item_id"])] = item  # last occurrence wins
    return kept


def score_model(name: str, items: dict[str, dict]) -> dict:
    n_items = len(items)
    ok = [item for item in items.values() if item.get("status") == "ok"]
    total = sum((Decimal(str(item["score"])) for item in ok), Decimal("0"))
    score = q(total / n_items) if n_items else Decimal("0.0000")
    coverage = q(Decimal(len(ok)) / Decimal(n_items)) if n_items else Decimal("0.0000")
    return {
        "name": name,
        "score": float(score),
        "coverage": float(coverage),
        "n_items": n_items,
        "ok_items": len(ok),
        "insufficient_coverage": coverage < COVERAGE_FLOOR,
    }


def rank(models: list[dict]) -> list[str]:
    clean = [m for m in models if not m["insufficient_coverage"]]
    flagged = [m for m in models if m["insufficient_coverage"]]
    clean.sort(key=lambda m: (-m["score"], m["name"]))
    flagged.sort(key=lambda m: m["name"])
    return [m["name"] for m in clean + flagged]


def score_round(runs_dir: Path) -> dict:
    models = []
    for path in sorted(Path(runs_dir).glob("*.jsonl")):
        models.append(score_model(path.stem, load_run(path)))
    models.sort(key=lambda m: m["name"])
    return {"models": models, "ranking": rank(models)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = score_round(Path(args.runs))
    Path(args.out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
