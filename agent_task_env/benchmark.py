"""Compare policies across many generated instances.

One instance tells you what happened once. Twenty instances tell you which
policy is better, and by how much, which is the only version of the claim worth
making. Every number here is reproducible from the seeds alone.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence

from . import generator, policies, registry
from .scoring import score


@dataclass
class PolicySummary:
    policy: str
    mean: float
    median: float
    best: int
    worst: int
    wins: int

    def as_dict(self) -> Dict[str, object]:
        return {
            "policy": self.policy,
            "mean": self.mean,
            "median": self.median,
            "best": self.best,
            "worst": self.worst,
            "wins": self.wins,
        }


def seed_range(count: int, start: int = 1) -> List[int]:
    if count < 1:
        raise ValueError("need at least one seed")
    return list(range(start, start + count))


def scores_by_seed(
    seeds: Iterable[int],
    policy_names: Sequence[str] | None = None,
    **params: object,
) -> Dict[int, Dict[str, int]]:
    """Score every policy on every seed. Returns {seed: {policy: score}}."""
    names = list(policy_names or registry.names())
    for name in names:
        if name not in registry.ALL:
            raise ValueError(f"unknown policy {name!r}, choose from {registry.names()}")

    out: Dict[int, Dict[str, int]] = {}
    for seed in seeds:
        instance = generator.generate(seed, **params)  # type: ignore[arg-type]
        out[seed] = {
            name: score(instance, policies.run(instance, registry.ALL[name]).assignments).score
            for name in names
        }
    return out


def sweep(
    seeds: Iterable[int],
    policy_names: Sequence[str] | None = None,
    **params: object,
) -> List[PolicySummary]:
    """Aggregate per-policy results across seeds, best mean first."""
    names = list(policy_names or registry.names())
    per_seed = scores_by_seed(seeds, names, **params)
    if not per_seed:
        raise ValueError("no seeds to sweep")

    wins = {name: 0 for name in names}
    for row in per_seed.values():
        top = max(row.values())
        for name, value in row.items():
            if value == top:
                wins[name] += 1

    summaries: List[PolicySummary] = []
    for name in names:
        values = [row[name] for row in per_seed.values()]
        summaries.append(
            PolicySummary(
                policy=name,
                mean=round(statistics.fmean(values), 1),
                median=float(statistics.median(values)),
                best=max(values),
                worst=min(values),
                wins=wins[name],
            )
        )
    summaries.sort(key=lambda s: (-s.mean, s.policy))
    return summaries
