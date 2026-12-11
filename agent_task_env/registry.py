"""One place that knows every policy, scripted or searched.

Kept separate from policies.py so the scripted baselines stay a small, readable
file and the planner can import them without a circular import.
"""

from __future__ import annotations

from typing import Callable, Dict, List

from . import planner, policies

Policy = Callable[[object], None]

ALL: Dict[str, Policy] = {**policies.POLICIES, "beam": planner.beam_policy()}


def names() -> List[str]:
    return sorted(ALL)


def get(name: str) -> Policy:
    try:
        return ALL[name]
    except KeyError:
        raise KeyError(f"unknown policy {name!r}, choose from {names()}") from None
