"""Two fixed instances.

Every ticket here is invented for the exercise. There is no real customer data
in this repo and there never should be.

steady: three queues with ten hours each, twelve tickets, twenty-one hours of
        work. Everything fits, so a decent policy can finish the day clean.
        This is the sanity check.
surge:  the same three queues with eight hours each, sixteen tickets, and
        twenty-nine hours of work. More than the day can hold, so something has
        to be left out, and the interesting question becomes which something.
hard:   generated from a fixed seed at a load of 1.35, so the day is 35% over
        capacity. No scripted policy finishes it cleanly. This is the one that
        stops the numbers being about two hand-made instances.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Dict

from . import generator
from .models import Instance, Queue, Ticket

_STEADY_TICKETS = (
    Ticket("T-001", severity=1, effort=2, deadline=5),
    Ticket("T-002", severity=2, effort=1, deadline=9),
    Ticket("T-003", severity=1, effort=3, deadline=4),
    Ticket("T-004", severity=3, effort=1, deadline=13),
    Ticket("T-005", severity=2, effort=2, deadline=7),
    Ticket("T-006", severity=1, effort=1, deadline=3),
    Ticket("T-007", severity=3, effort=2, deadline=12),
    Ticket("T-008", severity=2, effort=3, deadline=10),
    Ticket("T-009", severity=1, effort=2, deadline=6),
    Ticket("T-010", severity=3, effort=1, deadline=14),
    Ticket("T-011", severity=2, effort=2, deadline=8),
    Ticket("T-012", severity=3, effort=1, deadline=11),
)

_SURGE_TICKETS = (
    Ticket("S-01", severity=1, effort=2, deadline=4),
    Ticket("S-02", severity=2, effort=1, deadline=9),
    Ticket("S-03", severity=1, effort=3, deadline=3),
    Ticket("S-04", severity=3, effort=1, deadline=15),
    Ticket("S-05", severity=2, effort=2, deadline=7),
    Ticket("S-06", severity=1, effort=1, deadline=5),
    Ticket("S-07", severity=3, effort=2, deadline=13),
    Ticket("S-08", severity=2, effort=3, deadline=10),
    Ticket("S-09", severity=1, effort=2, deadline=6),
    Ticket("S-10", severity=3, effort=1, deadline=16),
    Ticket("S-11", severity=2, effort=2, deadline=8),
    Ticket("S-12", severity=3, effort=1, deadline=14),
    Ticket("S-13", severity=1, effort=3, deadline=11),
    Ticket("S-14", severity=2, effort=2, deadline=12),
    Ticket("S-15", severity=3, effort=1, deadline=7),
    Ticket("S-16", severity=2, effort=2, deadline=13),
)


def steady() -> Instance:
    return Instance(
        name="steady",
        queues=(Queue("billing", 10), Queue("technical", 10), Queue("general", 10)),
        tickets=_STEADY_TICKETS,
        note="enough capacity for the day; a clean run is possible",
    )


def surge() -> Instance:
    return Instance(
        name="surge",
        queues=(Queue("billing", 8), Queue("technical", 8), Queue("general", 8)),
        tickets=_SURGE_TICKETS,
        note="more work than the day holds; some tickets must be left out",
    )


HARD_SEED = 20261211


def hard() -> Instance:
    """A generated instance that no scripted policy finishes cleanly.

    Fixed seed, so it is the same instance every time and can be recorded in a
    trajectory like any other.
    """
    return replace(generator.generate(HARD_SEED), name="hard")


INSTANCES: Dict[str, callable] = {"steady": steady, "surge": surge, "hard": hard}


def get(name: str) -> Instance:
    try:
        factory = INSTANCES[name]
    except KeyError:
        raise KeyError(f"unknown instance {name!r}, choose from {sorted(INSTANCES)}") from None
    return factory()
