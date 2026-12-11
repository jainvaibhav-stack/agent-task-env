"""Core data types for the ticket-routing task.

The task is deliberately small and fully deterministic: a set of support
tickets has to be dispatched to a set of queues, and each queue works through
its tickets one at a time. Nothing here is random, so the same instance always
produces the same result.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Ticket:
    """A unit of work waiting to be routed.

    id:        stable identifier, e.g. "T-001"
    severity:  1 = highest priority, 3 = lowest
    effort:    working hours the queue spends on it
    deadline:  hour of the day by which it should be finished (its SLA)
    """

    id: str
    severity: int
    effort: int
    deadline: int

    def __post_init__(self) -> None:
        if self.severity not in (1, 2, 3):
            raise ValueError(f"{self.id}: severity must be 1, 2 or 3")
        if self.effort < 1:
            raise ValueError(f"{self.id}: effort must be at least 1 hour")
        if self.deadline < 1:
            raise ValueError(f"{self.id}: deadline must be at least 1")


@dataclass(frozen=True)
class Queue:
    """A team that processes tickets back to back, one at a time.

    capacity is the hour of the day at which the queue stops working, so
    Queue("billing", 10) means billing must be finished by hour 10.
    """

    id: str
    capacity: int

    def __post_init__(self) -> None:
        if self.capacity < 1:
            raise ValueError(f"{self.id}: capacity must be at least 1 hour")


@dataclass(frozen=True)
class Instance:
    """One routing problem: the queues, the tickets, and a name for the report."""

    name: str
    queues: Tuple[Queue, ...]
    tickets: Tuple[Ticket, ...]
    note: str = ""

    def ticket(self, ticket_id: str) -> Ticket:
        for t in self.tickets:
            if t.id == ticket_id:
                return t
        raise KeyError(ticket_id)

    @property
    def total_effort(self) -> int:
        return sum(t.effort for t in self.tickets)

    @property
    def total_capacity(self) -> int:
        return sum(q.capacity for q in self.queues)
