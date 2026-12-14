#!/usr/bin/env python3
"""Score a round of run files. Produces the published leaderboard."""
import argparse
import json
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path

PLACES = Decimal("0.0001")


def round4(value):
    return float(Decimal(value).quantize(PLACES, rounding=ROUND_HALF_EVEN))


def load_run(path):
    items = {}
    for line in Path(path).read_text().splitlines():
        if line.strip():
            item = json.loads(line)
            items.setdefault(item["item_id"], item)  # keep the first one we see
    return items


def score_model(name, items):
    ok = [item for item in items.values() if item["status"] == "ok"]
    total = sum(Decimal(str(item["score"])) for item in ok)
    denominator = len(ok) or 1
    return {
        "name": name,
        "score": round4(total / Decimal(denominator)),
        "coverage": round4(Decimal(len(ok)) / Decimal(len(items))) if items else 0.0,
        "n_items": len(items),
        "ok_items": len(ok),
        "insufficient_coverage": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    models = [score_model(path.stem, load_run(path)) for path in sorted(Path(args.runs).glob("*.jsonl"))]
    models.sort(key=lambda m: m["name"])
    ranking = [m["name"] for m in sorted(models, key=lambda m: (-m["score"], m["name"]))]
    Path(args.out).write_text(json.dumps({"models": models, "ranking": ranking}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
