"""Scripted policies, used as baselines.

A policy is a function that drives the environment until it stops. The point of
having three is to check that the scorer separates good routing from bad routing
on the same instance, rather than rewarding whatever runs first.
"""

from __future__ import annotations

from typing import Callable, Dict

from .env import TicketQueueEnv
from .models import Ticket

Policy = Callable[[TicketQueueEnv], None]


def _dispatch(env: TicketQueueEnv, key: Callable[[Ticket], tuple]) -> None:
    """Route the best ticket by key into the queue that frees up first."""
    while True:
        open_tickets = env.open_tickets()
        if not open_tickets:
            return
        open_tickets.sort(key=key)
        placed = False
        for ticket in open_tickets:
            queues = env.feasible_queues(ticket)
            if not queues:
                continue
            queue_id = min(queues, key=lambda q: (env.queue_free_at(q), q))
            env.step(ticket.id, queue_id)
            placed = True
            break
        if not placed:
            # Nothing left fits inside working hours. The rest stays unrouted
            # and the scorer charges for it.
            return


def edf(env: TicketQueueEnv) -> None:
    """Earliest deadline first, into whichever queue frees up first."""
    _dispatch(env, key=lambda t: (t.deadline, t.severity, t.id))


def severity_first(env: TicketQueueEnv) -> None:
    """Highest severity first, deadlines treated as secondary."""
    _dispatch(env, key=lambda t: (t.severity, t.deadline, t.id))


def latest_deadline_first(env: TicketQueueEnv) -> None:
    """Worst first on purpose: the loosest deadline goes out the door first."""
    _dispatch(env, key=lambda t: (-t.deadline, t.severity, t.id))


POLICIES: Dict[str, Policy] = {
    "edf": edf,
    "severity": severity_first,
    "latest-deadline-first": latest_deadline_first,
}


def run(instance, policy: Policy) -> TicketQueueEnv:
    env = TicketQueueEnv(instance)
    policy(env)
    return env
