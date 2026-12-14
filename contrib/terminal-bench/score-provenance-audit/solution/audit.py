#!/usr/bin/env python3
"""Build /app/audit.json: what the published leaderboard got wrong, and why."""
from __future__ import annotations

import argparse
import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from pathlib import Path

PLACES = Decimal("0.0001")
COVERAGE_FLOOR = Decimal("0.90")
CODES = ("DEDUPE_KEPT_FIRST", "DROPPED_ERRORS", "ROUNDING_MODE")


def q(value: Decimal, mode=ROUND_HALF_UP) -> Decimal:
    return value.quantize(PLACES, rounding=mode)


def load_run(path: Path, dedupe: str) -> dict[str, dict]:
    kept: dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        item = json.loads(line)
        key = str(item["item_id"])
        if dedupe == "first" and key in kept:
            continue
        kept[key] = item
    return kept


def score(items: dict[str, dict], drop_errors: bool, banker: bool) -> tuple[Decimal, Decimal]:
    if drop_errors:
        ok = [i for i in items.values() if i.get("status") == "ok"]
        denominator = len(ok)
    else:
        ok = [i for i in items.values() if i.get("status") == "ok"]
        denominator = len(items)
    if denominator == 0:
        return Decimal("0.0000"), Decimal("0.0000")
    total = sum((Decimal(str(i["score"])) for i in ok), Decimal("0"))
    mode = ROUND_HALF_EVEN if banker else ROUND_HALF_UP
    return q(total / denominator, mode), q(Decimal(len(ok)) / Decimal(denominator), mode)


def rank(scores: dict[str, Decimal], coverage: dict[str, Decimal], honour_coverage: bool) -> list[str]:
    names = list(scores)
    if honour_coverage:
        clean = [n for n in names if coverage[n] >= COVERAGE_FLOOR]
        flagged = [n for n in names if coverage[n] < COVERAGE_FLOOR]
        clean.sort(key=lambda n: (-scores[n], n))
        flagged.sort()
        return clean + flagged
    return sorted(names, key=lambda n: (-scores[n], n))


def build(runs_dir: Path) -> dict:
    paths = sorted(Path(runs_dir).glob("*.jsonl"))
    published_scores: dict[str, Decimal] = {}
    published_cov: dict[str, Decimal] = {}
    corrected_scores: dict[str, Decimal] = {}
    corrected_cov: dict[str, Decimal] = {}
    single: dict[str, dict[str, Decimal]] = {code: {} for code in CODES}
    for path in paths:
        name = path.stem
        last = load_run(path, "last")
        first = load_run(path, "first")
        published_scores[name], published_cov[name] = score(first, drop_errors=True, banker=True)
        corrected_scores[name], corrected_cov[name] = score(last, drop_errors=False, banker=False)
        single["DEDUPE_KEPT_FIRST"][name], _ = score(last, drop_errors=True, banker=True)
        single["DROPPED_ERRORS"][name], _ = score(first, drop_errors=False, banker=True)
        single["ROUNDING_MODE"][name], _ = score(first, drop_errors=True, banker=False)

    corrected_rank = rank(corrected_scores, corrected_cov, honour_coverage=True)

    models = []
    for name in sorted(published_scores):
        causes = [code for code in CODES if single[code][name] != published_scores[name]]
        if corrected_cov[name] < COVERAGE_FLOOR:
            causes.append("COVERAGE_IGNORED")
        models.append({
            "name": name,
            "published": float(published_scores[name]),
            "corrected": float(corrected_scores[name]),
            "delta": float(q(corrected_scores[name] - published_scores[name])),
            "causes": causes,
        })
    flagged = sorted(n for n in corrected_cov if corrected_cov[n] < COVERAGE_FLOOR)
    return {"models": models, "ranking_corrected": corrected_rank, "insufficient_coverage": flagged}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    Path(args.out).write_text(json.dumps(build(Path(args.runs)), indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
