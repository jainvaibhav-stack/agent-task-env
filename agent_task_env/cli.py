"""Command line entry point.

    python3 -m agent_task_env --instance steady --policy all
    python3 -m agent_task_env run --instance surge --policy edf
    python3 -m agent_task_env record --instance surge --policy edf --out runs/surge-edf.json
    python3 -m agent_task_env eval runs/*.json --min-score 40
    python3 -m agent_task_env sweep --seeds 20
    python3 -m agent_task_env demo --out demo/index.html

With no subcommand the first form is assumed, so the plain run stays short.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from . import benchmark, data, evaluate, policies, registry, render, trajectory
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


def _check_policy(parser: argparse.ArgumentParser, name: str) -> None:
    if name not in registry.ALL:
        parser.error(f"unknown policy {name!r}, choose from {registry.names()}")


def cmd_run(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    instance = data.get(args.instance)
    names = registry.names() if args.policy == "all" else [args.policy]
    for name in names:
        _check_policy(parser, name)

    results = []
    for name in names:
        env = policies.run(instance, registry.ALL[name])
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


def cmd_record(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    _check_policy(parser, args.policy)
    record = trajectory.build(args.instance, args.policy)
    path = trajectory.write(record, args.out)
    if args.json:
        print(json.dumps({"path": str(path), **record.to_dict()}, indent=2))
    else:
        print(f"wrote {path}  ({len(record.actions)} actions, score {record.report['score']})")
    return 0


def cmd_eval(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    results = evaluate.gate(args.paths, min_score=args.min_score)
    if args.json:
        print(json.dumps([r.as_dict() for r in results], indent=2))
    else:
        for result in results:
            status = "PASS" if result.ok else "FAIL"
            print(f"{status}  {result.path}  score {result.score}")
            for reason in result.reasons:
                print(f"      {reason}")
    return 0 if evaluate.passed(results) else 1


def cmd_sweep(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    try:
        seeds = benchmark.seed_range(args.seeds, args.start)
        summaries = benchmark.sweep(
            seeds,
            tickets=args.tickets,
            queues=args.queues,
            horizon=args.horizon,
            load=args.load,
        )
    except ValueError as exc:
        parser.error(str(exc))
        return 2

    if args.json:
        print(json.dumps([s.as_dict() for s in summaries], indent=2))
        return 0

    print(
        f"{len(seeds)} generated instances  tickets {args.tickets}  queues {args.queues}  "
        f"horizon {args.horizon}h  load {args.load:g}  seeds {seeds[0]}-{seeds[-1]}"
    )
    print()
    print(f"{'policy':<24}{'mean':>7}{'median':>8}{'best':>6}{'worst':>7}{'wins':>6}")
    for summary in summaries:
        print(
            f"{summary.policy:<24}{summary.mean:>7}{summary.median:>8.1f}"
            f"{summary.best:>6}{summary.worst:>7}{summary.wins:>6}"
        )
    return 0


def cmd_demo(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    names = registry.names() if args.policy == "all" else args.policy.split(",")
    for name in names:
        _check_policy(parser, name)

    try:
        instances = [data.get(name.strip()) for name in args.instances.split(",")]
    except KeyError as exc:
        parser.error(str(exc))
        return 2

    path = render.write(args.out, instances, names)
    if args.json:
        print(json.dumps({"path": str(path), "bytes": path.stat().st_size}, indent=2))
    else:
        print(f"wrote {path}  ({path.stat().st_size} bytes, {len(instances)} instances, {len(names)} policies)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent-task-env", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run a policy and print the schedule and score")
    run.add_argument("--instance", default="steady", choices=sorted(data.INSTANCES))
    run.add_argument("--policy", default="all", help="a policy name, or 'all' to compare")
    run.add_argument("--json", action="store_true", help="machine readable output")
    run.set_defaults(func=cmd_run)

    record = sub.add_parser("record", help="run a policy and save the trajectory as JSON")
    record.add_argument("--instance", default="steady", choices=sorted(data.INSTANCES))
    record.add_argument("--policy", default="edf")
    record.add_argument("--out", required=True, help="path to write, e.g. runs/steady-edf.json")
    record.add_argument("--json", action="store_true", help="print the trajectory as JSON")
    record.set_defaults(func=cmd_record)

    ev = sub.add_parser("eval", help="check stored trajectories: replayable, honest, above floor")
    ev.add_argument("paths", nargs="+", help="trajectory files")
    ev.add_argument("--min-score", type=int, default=0, help="lowest acceptable score")
    ev.add_argument("--json", action="store_true", help="machine readable output")
    ev.set_defaults(func=cmd_eval)

    sweep = sub.add_parser("sweep", help="compare policies across generated instances")
    sweep.add_argument("--seeds", type=int, default=20, help="how many instances to generate")
    sweep.add_argument("--start", type=int, default=1, help="first seed")
    sweep.add_argument("--tickets", type=int, default=16)
    sweep.add_argument("--queues", type=int, default=3)
    sweep.add_argument("--horizon", type=int, default=8, help="hours each queue works")
    sweep.add_argument("--load", type=float, default=1.35, help="effort divided by capacity")
    sweep.add_argument("--json", action="store_true", help="machine readable output")
    sweep.set_defaults(func=cmd_sweep)

    demo = sub.add_parser("demo", help="write a self-contained HTML page of real runs")
    demo.add_argument("--out", default="demo/index.html", help="where to write the page")
    demo.add_argument("--instances", default="steady,surge,hard", help="comma separated instance names")
    demo.add_argument("--policy", default="all", help="a policy name, a comma separated list, or 'all'")
    demo.add_argument("--json", action="store_true", help="machine readable output")
    demo.set_defaults(func=cmd_demo)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if not raw or raw[0].startswith("-"):
        raw = ["run"] + raw
    parser = build_parser()
    args = parser.parse_args(raw)
    return args.func(args, parser)


if __name__ == "__main__":
    raise SystemExit(main())
