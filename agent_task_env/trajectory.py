"""Recording, replaying and verifying a finished run.

A trajectory is the smallest honest record of a run: which instance it was,
which actions were taken in which order, and what the scorer said afterwards.
Nothing about how the actions were chosen is stored, so the same file can be
replayed and re-scored later, by CI or by someone else, without trusting the
run that produced it.

If a stored report disagrees with a fresh replay, one of the two is wrong and
the gate refuses the file. That is the whole point of writing it down.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

from . import data, policies
from .env import TicketQueueEnv
from .scoring import score

FORMAT = "agent-task-env/trajectory/v1"

# Fields of the stored report that a replay must reproduce exactly.
CHECKED_FIELDS = (
    "score",
    "sla_breaches",
    "lateness_hours",
    "unrouted",
    "inversions",
    "makespan",
    "queue_load",
    "penalty",
)


class TrajectoryError(ValueError):
    """A trajectory that cannot be read, replayed or trusted."""


@dataclass(frozen=True)
class Trajectory:
    instance: str
    policy: str
    actions: Tuple[Tuple[str, str], ...]
    report: Dict[str, Any]
    format: str = FORMAT

    def to_dict(self) -> Dict[str, Any]:
        return {
            "format": self.format,
            "instance": self.instance,
            "policy": self.policy,
            "actions": [{"ticket": t, "queue": q} for t, q in self.actions],
            "report": dict(self.report),
        }

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Trajectory":
        if not isinstance(raw, dict):
            raise TrajectoryError("trajectory must be a JSON object")
        fmt = raw.get("format")
        if fmt != FORMAT:
            raise TrajectoryError(f"unsupported format {fmt!r}, expected {FORMAT!r}")
        instance = raw.get("instance")
        if instance not in data.INSTANCES:
            raise TrajectoryError(f"unknown instance {instance!r}")
        actions_raw = raw.get("actions")
        if not isinstance(actions_raw, list):
            raise TrajectoryError("actions must be a list")
        actions: List[Tuple[str, str]] = []
        for index, item in enumerate(actions_raw):
            if not isinstance(item, dict) or "ticket" not in item or "queue" not in item:
                raise TrajectoryError(f"action {index} must have a ticket and a queue")
            actions.append((str(item["ticket"]), str(item["queue"])))
        report = raw.get("report")
        if not isinstance(report, dict):
            raise TrajectoryError("report must be an object")
        return cls(
            instance=instance,
            policy=str(raw.get("policy", "unknown")),
            actions=tuple(actions),
            report=report,
        )


def record(instance_name: str, policy_name: str, env: TicketQueueEnv) -> Trajectory:
    """Build a trajectory from a finished environment."""
    report = score(env.instance, env.assignments).as_dict()
    return Trajectory(
        instance=instance_name,
        policy=policy_name,
        actions=tuple((a.ticket_id, a.queue_id) for a in env.assignments),
        report=report,
    )


def write(trajectory: Trajectory, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(trajectory.to_dict(), indent=2) + "\n", encoding="utf-8")
    return target


def read(path: str | Path) -> Trajectory:
    source = Path(path)
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise TrajectoryError(f"{source}: no such file") from None
    except json.JSONDecodeError as exc:
        raise TrajectoryError(f"{source}: not valid JSON ({exc.msg})") from None
    return Trajectory.from_dict(raw)


def replay(trajectory: Trajectory) -> TicketQueueEnv:
    """Re-run the recorded actions. Any rejected action means the record is wrong."""
    env = TicketQueueEnv(data.get(trajectory.instance))
    for index, (ticket_id, queue_id) in enumerate(trajectory.actions):
        result = env.step(ticket_id, queue_id)
        if not result.ok:
            raise TrajectoryError(
                f"action {index} ({ticket_id} -> {queue_id}) rejected: {result.reason}"
            )
    return env


def verify(trajectory: Trajectory) -> List[str]:
    """Differences between the stored report and a fresh replay. Empty means clean."""
    env = replay(trajectory)
    fresh = score(env.instance, env.assignments).as_dict()
    problems: List[str] = []
    for field in CHECKED_FIELDS:
        if field not in trajectory.report:
            problems.append(f"report is missing {field}")
        elif trajectory.report[field] != fresh[field]:
            problems.append(
                f"{field} says {trajectory.report[field]!r} but replay gives {fresh[field]!r}"
            )
    return problems


def build(instance_name: str, policy_name: str) -> Trajectory:
    """Run a named policy and return its trajectory."""
    instance = data.get(instance_name)
    if policy_name not in policies.POLICIES:
        raise TrajectoryError(
            f"unknown policy {policy_name!r}, choose from {sorted(policies.POLICIES)}"
        )
    env = policies.run(instance, policies.POLICIES[policy_name])
    return record(instance_name, policy_name, env)
