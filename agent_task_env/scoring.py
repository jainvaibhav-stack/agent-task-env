"""Deterministic scoring for a finished run.

The scorer is the honest part of this repo: it takes an instance and the list
of accepted assignments, and returns a number for how badly the run went. Three
things cost points, in order of severity:

- a ticket left unrouted (10 points each): work that never happened
- an hour of lateness past an SLA (4 points each): work that happened too late
- a priority inversion (1 point each): a looser deadline dispatched ahead of a
  tighter one in the same queue

The weights were rebased on day three. The first set was three times heavier,
which was fine on a roomy instance and useless on a loaded one: with four
tickets that no schedule can fit, every policy scored zero and the score stopped
telling good routing from bad. The ratios are unchanged, only the scale.

Nothing here looks at how the run was produced. A scripted baseline, a language
model and a human all get scored by the same function.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence

from .env import Assignment
from .models import Instance

PENALTY_PER_UNROUTED = 10
PENALTY_PER_LATE_HOUR = 4
PENALTY_PER_INVERSION = 1
BASE_SCORE = 100


@dataclass
class ScoreReport:
    score: int
    sla_breaches: int
    lateness_hours: int
    unrouted: int
    inversions: int
    makespan: int
    queue_load: Dict[str, int]
    penalty: int = 0
    notes: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict[str, object]:
        return {
            "score": self.score,
            "sla_breaches": self.sla_breaches,
            "lateness_hours": self.lateness_hours,
            "unrouted": self.unrouted,
            "inversions": self.inversions,
            "makespan": self.makespan,
            "queue_load": dict(self.queue_load),
            "penalty": self.penalty,
            "notes": list(self.notes),
        }


def count_inversions(instance: Instance, assignments: Sequence[Assignment]) -> int:
    """Pairs inside one queue where a looser deadline went out first."""
    tickets = {t.id: t for t in instance.tickets}
    by_queue: Dict[str, List[Assignment]] = {q.id: [] for q in instance.queues}
    for a in assignments:
        by_queue.setdefault(a.queue_id, []).append(a)

    inversions = 0
    for rows in by_queue.values():
        for i, earlier in enumerate(rows):
            for later in rows[i + 1 :]:
                if tickets[later.ticket_id].deadline < tickets[earlier.ticket_id].deadline:
                    inversions += 1
    return inversions


def score(instance: Instance, assignments: Sequence[Assignment]) -> ScoreReport:
    tickets = {t.id: t for t in instance.tickets}
    routed = {a.ticket_id for a in assignments}
    unrouted = [t for t in instance.tickets if t.id not in routed]

    sla_breaches = 0
    lateness_hours = 0
    for a in assignments:
        ticket = tickets[a.ticket_id]
        if a.finish > ticket.deadline:
            sla_breaches += 1
            lateness_hours += a.finish - ticket.deadline

    inversions = count_inversions(instance, assignments)

    queue_load: Dict[str, int] = {q.id: 0 for q in instance.queues}
    for a in assignments:
        queue_load[a.queue_id] = queue_load.get(a.queue_id, 0) + tickets[a.ticket_id].effort
    makespan = max((a.finish for a in assignments), default=0)

    penalty = (
        PENALTY_PER_UNROUTED * len(unrouted)
        + PENALTY_PER_LATE_HOUR * lateness_hours
        + PENALTY_PER_INVERSION * inversions
    )
    result = max(0, BASE_SCORE - penalty)

    notes: List[str] = []
    if unrouted:
        notes.append("left unrouted: " + ", ".join(t.id for t in unrouted))
    if inversions:
        notes.append(f"{inversions} inversion(s) inside a queue")
    if sla_breaches:
        notes.append(f"{sla_breaches} ticket(s) finished after their SLA")
    if not notes:
        notes.append("clean run: every ticket routed, every SLA met, no inversions")

    return ScoreReport(
        score=result,
        sla_breaches=sla_breaches,
        lateness_hours=lateness_hours,
        unrouted=len(unrouted),
        inversions=inversions,
        makespan=makespan,
        queue_load=queue_load,
        penalty=penalty,
        notes=notes,
    )
