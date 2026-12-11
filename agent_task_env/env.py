"""A sequential dispatch environment.

An agent sees which tickets are still open and when each queue will next be
free, then routes one ticket to one queue per step. Routing is instantaneous:
the queue's own work is what takes time. A queue processes its tickets back to
back, so the order a policy chooses inside a queue decides who starts first.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from .models import Instance, Queue, Ticket


@dataclass(frozen=True)
class Assignment:
    """One routing decision that the environment accepted."""

    ticket_id: str
    queue_id: str
    start: int
    finish: int
    deadline: int
    severity: int

    def as_dict(self) -> Dict[str, object]:
        return {
            "ticket_id": self.ticket_id,
            "queue_id": self.queue_id,
            "start": self.start,
            "finish": self.finish,
            "deadline": self.deadline,
            "severity": self.severity,
        }


@dataclass(frozen=True)
class Observation:
    """What the agent gets to see before each decision."""

    routed: int
    open_tickets: Tuple[str, ...]
    queue_free_at: Dict[str, int]
    queue_room: Dict[str, int]


@dataclass(frozen=True)
class StepResult:
    """Outcome of one action. A rejected action never changes the state."""

    ok: bool
    reason: str
    observation: Observation


class TicketQueueEnv:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self._tickets = {t.id: t for t in instance.tickets}
        self._queues = {q.id: q for q in instance.queues}
        self.reset()

    # -- lifecycle ---------------------------------------------------------
    def reset(self) -> Observation:
        self.assignments: List[Assignment] = []
        self._assigned: set = set()
        self._queue_free: Dict[str, int] = {q.id: 0 for q in self.instance.queues}
        return self.observation()

    def clone(self) -> "TicketQueueEnv":
        """A copy that can be stepped without touching this one.

        Planners need to try an action, look at the consequence and throw it
        away. Copying state is cheaper to reason about than undoing a step.
        """
        other = TicketQueueEnv(self.instance)
        other.assignments = list(self.assignments)
        other._assigned = set(self._assigned)
        other._queue_free = dict(self._queue_free)
        return other

    # -- reading state -----------------------------------------------------
    def observation(self) -> Observation:
        return Observation(
            routed=len(self.assignments),
            open_tickets=tuple(t.id for t in self.open_tickets()),
            queue_free_at=dict(self._queue_free),
            queue_room={q.id: q.capacity - self._queue_free[q.id] for q in self.instance.queues},
        )

    def ticket(self, ticket_id: str) -> Ticket:
        return self._tickets[ticket_id]

    def queue(self, queue_id: str) -> Queue:
        return self._queues[queue_id]

    def open_tickets(self) -> List[Ticket]:
        """Every ticket not routed yet, in instance order."""
        return [t for t in self.instance.tickets if t.id not in self._assigned]

    def queue_free_at(self, queue_id: str) -> int:
        return self._queue_free[queue_id]

    def feasible_queues(self, ticket: Ticket) -> List[str]:
        """Queues where this ticket would still finish inside working hours."""
        out: List[str] = []
        for q in self.instance.queues:
            if self._queue_free[q.id] + ticket.effort <= q.capacity:
                out.append(q.id)
        return out

    @property
    def done(self) -> bool:
        return not self.open_tickets()

    # -- acting ------------------------------------------------------------
    def step(self, ticket_id: str, queue_id: str) -> StepResult:
        if ticket_id in self._assigned:
            return StepResult(False, "ticket already assigned", self.observation())
        ticket = self._tickets.get(ticket_id)
        if ticket is None:
            return StepResult(False, f"unknown ticket {ticket_id!r}", self.observation())
        queue = self._queues.get(queue_id)
        if queue is None:
            return StepResult(False, f"unknown queue {queue_id!r}", self.observation())

        start = self._queue_free[queue.id]
        finish = start + ticket.effort
        if finish > queue.capacity:
            return StepResult(
                False,
                f"{queue.id} would finish at {finish}, capacity is {queue.capacity}",
                self.observation(),
            )

        self._assigned.add(ticket.id)
        self._queue_free[queue.id] = finish
        self.assignments.append(
            Assignment(
                ticket_id=ticket.id,
                queue_id=queue.id,
                start=start,
                finish=finish,
                deadline=ticket.deadline,
                severity=ticket.severity,
            )
        )
        return StepResult(True, "assigned", self.observation())
