"""Seeded instance generator.

Two hand-made instances prove nothing about whether a policy is any good: they
might simply be instances that one policy happens to like. The generator makes
instances from a seed, so a comparison can be run over many of them and the
result is about the policy rather than about the instance.

Everything is seeded. The same seed and parameters always produce the same
instance, which is what lets a generated instance be recorded in a trajectory
and replayed later.
"""

from __future__ import annotations

import random
from typing import Dict, List, Tuple

from .models import Instance, Queue, Ticket

EFFORT_CHOICES = (1, 1, 2, 2, 2, 3)


def generate(
    seed: int,
    tickets: int = 16,
    queues: int = 3,
    horizon: int = 8,
    load: float = 1.35,
) -> Instance:
    """Build an instance from a seed.

    load is total effort divided by total capacity. Below 1.0 the day has room,
    at 1.0 it is exactly full, above 1.0 something has to be left out.
    """
    if tickets < 1:
        raise ValueError("tickets must be at least 1")
    if queues < 1:
        raise ValueError("queues must be at least 1")
    if horizon < 1:
        raise ValueError("horizon must be at least 1")
    if load <= 0:
        raise ValueError("load must be positive")

    target_effort = round(load * queues * horizon)
    if not tickets <= target_effort <= tickets * 3:
        raise ValueError(
            f"cannot spread {target_effort}h of work over {tickets} tickets of 1-3h each; "
            f"tickets must be between {target_effort // 3 + 1} and {target_effort}"
        )

    rng = random.Random(seed)

    efforts = [1] * tickets
    remaining = target_effort - tickets
    while remaining > 0:
        index = rng.randrange(tickets)
        if efforts[index] < 3:
            efforts[index] += 1
            remaining -= 1

    # A mix of very tight, ordinary and effectively unbounded deadlines. The
    # tight ones are what make ordering matter.
    deadlines = [rng.randint(2, horizon + 2) for _ in range(tickets)]
    severities = [rng.choice((1, 2, 3)) for _ in range(tickets)]

    built: List[Ticket] = []
    for index in range(tickets):
        built.append(
            Ticket(
                id=f"G{index + 1:02d}",
                severity=severities[index],
                effort=efforts[index],
                deadline=deadlines[index],
            )
        )

    queue_list: Tuple[Queue, ...] = tuple(Queue(f"q{i + 1}", horizon) for i in range(queues))
    return Instance(
        name=f"gen-{seed}",
        queues=queue_list,
        tickets=tuple(built),
        note=f"generated: seed {seed}, load {load:g}, horizon {horizon}h",
    )


def hardness(instance: Instance) -> Dict[str, float]:
    """A few numbers that say how pressed the day is."""
    total_effort = instance.total_effort
    total_capacity = instance.total_capacity
    horizon = max(q.capacity for q in instance.queues)
    tight = sum(1 for t in instance.tickets if t.deadline <= horizon // 2)
    return {
        "tickets": len(instance.tickets),
        "effort": total_effort,
        "capacity": total_capacity,
        "load": round(total_effort / total_capacity, 3),
        "tight_deadline_share": round(tight / len(instance.tickets), 3),
        "mean_effort": round(total_effort / len(instance.tickets), 3),
    }
