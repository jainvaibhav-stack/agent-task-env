"""Command line entry point: run one policy, or compare all of them."""

from __future__ import annotations

import argparse
import json
from typing import List

from . import data, policies
from .env import TicketQueueEnv
from .scoring import score


def _schedule_table(env: TicketQueueEnv) -> str:
    rows = ["ticket  queue        start  finish  deadline  severity"]
    for a in sorted(env.assignments, key=lambda a: (a.queue_id, a.start)):
        rows.append(
            f"{a.ticket_id:<7} {a.queue_id:<12} {a.start:>5} {a.finish:>7} "
            f"{a.deadline:>9} {a.severity:>9}"
        )
    return "\n".join(rows)


def _report(instance_name: str, policy_name: str, env: TicketQueueEnv) -> dict:
    report = score(env.instance, env.assignments)
    return {
        "instance": instance_name,
        "policy": policy_name,
        "routed": len(env.assignments),
        "of_tickets": len(env.instance.tickets),
        **report.as_dict(),
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent-task-env", description=__doc__)
    parser.add_argument("--instance", default="steady", choices=sorted(data.INSTANCES))
    parser.add_argument("--policy", default="all", help="a policy name, or 'all' to compare")
    parser.add_argument("--json", action="store_true", help="machine readable output")
    args = parser.parse_args(argv)

    instance = data.get(args.instance)
    names = sorted(policies.POLICIES) if args.policy == "all" else [args.policy]
    for name in names:
        if name not in policies.POLICIES:
            parser.error(f"unknown policy {name!r}, choose from {sorted(policies.POLICIES)}")

    results = []
    for name in names:
        env = policies.run(instance, policies.POLICIES[name])
        results.append((name, env, _report(instance.name, name, env)))

    if args.json:
        print(json.dumps([r[2] for r in results], indent=2))
        return 0

    print(f"instance: {instance.name}  ({instance.note})")
    print(
        f"tickets: {len(instance.tickets)}  effort: {instance.total_effort}h  "
        f"capacity: {instance.total_capacity}h  queues: {', '.join(q.id for q in instance.queues)}"
    )
    print()
    for name, env, report in results:
        print(f"== {name} ==")
        print(_schedule_table(env))
        print(
            f"score {report['score']}  routed {report['routed']}/{report['of_tickets']}  "
            f"late hours {report['lateness_hours']}  sla breaches {report['sla_breaches']}  "
            f"inversions {report['inversions']}  makespan {report['makespan']}"
        )
        for note in report["notes"]:
            print(f"  - {note}")
        print()

    if len(results) > 1:
        best = max(results, key=lambda r: r[2]["score"])
        print(f"best on this instance: {best[0]} ({best[2]['score']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
