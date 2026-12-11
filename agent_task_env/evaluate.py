"""The eval gate.

One job: take a stored trajectory file and decide whether it is still good
enough to be in the repository. A file fails if it cannot be replayed, if its
stored report does not match a fresh replay, or if it scores below the floor.

This is the piece that makes the numbers in the README enforceable instead of
decorative. Change the scorer and a stale trajectory fails CI the same day.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Sequence

from . import trajectory as traj


@dataclass
class GateResult:
    path: str
    ok: bool
    score: int
    reasons: List[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"path": self.path, "ok": self.ok, "score": self.score, "reasons": list(self.reasons)}


def check(path: str | Path, min_score: int = 0) -> GateResult:
    try:
        record = traj.read(path)
    except traj.TrajectoryError as exc:
        return GateResult(path=str(path), ok=False, score=0, reasons=[str(exc)])

    problems = traj.verify(record)
    if problems:
        return GateResult(path=str(path), ok=False, score=0, reasons=problems)

    score = int(record.report["score"])
    if score < min_score:
        return GateResult(
            path=str(path),
            ok=False,
            score=score,
            reasons=[f"score {score} is below the floor of {min_score}"],
        )
    return GateResult(path=str(path), ok=True, score=score, reasons=[])


def gate(paths: Sequence[str | Path], min_score: int = 0) -> List[GateResult]:
    return [check(path, min_score=min_score) for path in paths]


def passed(results: Iterable[GateResult]) -> bool:
    return all(result.ok for result in results)
