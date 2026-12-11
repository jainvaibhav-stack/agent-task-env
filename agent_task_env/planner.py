"""A planner that searches ahead instead of following a rule.

The scripted policies decide from the current state alone. This one keeps a
small number of partial plans alive at each level, scores each of them by
finishing the rest greedily, and at the end keeps the plan that actually scored
best. The objective is the scorer, which is the definition of the task, so it is
the honest thing to optimize.

What it is not: it does not learn, and it cannot beat the scorer. If it cannot
beat earliest deadline first on the same instances, that is the result.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from . import policies
from .env import TicketQueueEnv
from .models import Instance
from .scoring import score

DEFAULT_WIDTH = 3

Action = Tuple[str, str]


def _expand(env: TicketQueueEnv) -> List[TicketQueueEnv]:
    children: List[TicketQueueEnv] = []
    for ticket in env.open_tickets():
        for queue_id in env.feasible_queues(ticket):
            child = env.clone()
            child.step(ticket.id, queue_id)
            children.append(child)
    return children


def _rollout_score(env: TicketQueueEnv) -> int:
    """Finish this state with earliest deadline first and score the result."""
    finished = env.clone()
    policies.edf(finished)
    return score(finished.instance, finished.assignments).score


def search(instance: Instance, width: int = DEFAULT_WIDTH) -> List[Action]:
    """Return the best action sequence the beam found."""
    if width < 1:
        raise ValueError("width must be at least 1")

    root = TicketQueueEnv(instance)
    frontier: List[TicketQueueEnv] = [root]
    finished: List[TicketQueueEnv] = []

    while frontier:
        expanded: List[TicketQueueEnv] = []
        for node in frontier:
            children = _expand(node)
            if not children:
                # Nothing fits any more, so this plan is complete or stuck.
                finished.append(node)
            expanded.extend(children)
        if not expanded:
            break
        # Guided by how the rest of the day would go if the plan continued
        # greedily, then keep the best few to expand further.
        expanded.sort(key=_rollout_score, reverse=True)
        frontier = expanded[:width]

    finished.extend(frontier)
    if not finished:
        return []
    best = max(finished, key=lambda env: score(env.instance, env.assignments).score)
    return [(a.ticket_id, a.queue_id) for a in best.assignments]


def plan(instance: Instance, width: int = DEFAULT_WIDTH) -> TicketQueueEnv:
    """Run the search and replay its plan into a fresh environment."""
    env = TicketQueueEnv(instance)
    for ticket_id, queue_id in search(instance, width=width):
        env.step(ticket_id, queue_id)
    return env


def beam_policy(width: int = DEFAULT_WIDTH):
    """A policy shaped like the scripted ones, for the sweep and the gate."""

    def _policy(env: TicketQueueEnv) -> None:
        for ticket_id, queue_id in search(env.instance, width=width):
            env.step(ticket_id, queue_id)

    _policy.__name__ = f"beam-w{width}"
    return _policy
