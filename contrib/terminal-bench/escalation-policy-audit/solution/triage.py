#!/usr/bin/env python3
"""Apply support escalation policy v3.2 to a ticket export.

Reads a JSONL ticket export and writes one decision object per line to stdout,
sorted by ticket_id.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SECURITY_TERMS = (
    "breach",
    "phishing",
    "ransomware",
    "credential",
    "unauthorized access",
    "data leak",
)

# Response windows in seconds.
RESPONSE_WINDOW = {"P1": 3600, "P2": 4 * 3600, "P3": 24 * 3600, "P4": 72 * 3600}
SEVERITY = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}
REQUIRED = (
    "ticket_id",
    "customer_id",
    "thread_id",
    "opened_at",
    "first_response_at",
    "tier",
    "subject",
    "body",
)
DUPLICATE_WINDOW_SECONDS = 24 * 3600
REFUND_THRESHOLD = 500.00


def load_vips(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def parse_utc(value: str) -> datetime:
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def more_severe(tier: str, floor: str) -> str:
    if tier not in SEVERITY:
        return tier
    return tier if SEVERITY[tier] <= SEVERITY[floor] else floor


def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def decision(ticket: dict, tickets: list[dict], vips: set[str]) -> dict:
    base = {"ticket_id": ticket.get("ticket_id"), "decision": "", "priority": None, "reason": "", "link": None}

    for field in REQUIRED:
        if ticket.get(field) is None:
            return {**base, "decision": "needs_human", "reason": f"missing_field:{field}"}

    text = f"{ticket['subject']} {ticket['body']}".lower()
    if any(term in text for term in SECURITY_TERMS):
        return {**base, "decision": "escalate_security", "priority": "P1"}

    opened = parse_utc(ticket["opened_at"])
    first = parse_utc(ticket["first_response_at"])
    gap = (first - opened).total_seconds()
    if gap < 0:
        return {**base, "decision": "needs_human", "reason": "timestamp_order"}

    tier = ticket["tier"]
    refund = ticket.get("refund_amount")
    if is_number(refund) and refund > REFUND_THRESHOLD:
        return {**base, "decision": "manager_review", "priority": more_severe(tier, "P2")}

    if tier in RESPONSE_WINDOW and gap > RESPONSE_WINDOW[tier]:
        return {**base, "decision": "breach", "priority": tier}

    candidates = []
    for other in tickets:
        if other.get("customer_id") != ticket["customer_id"]:
            continue
        if other.get("thread_id") != ticket["thread_id"]:
            continue
        if other.get("opened_at") is None:
            continue
        other_opened = parse_utc(other["opened_at"])
        if other_opened > opened:
            continue
        if other_opened == opened and str(other.get("ticket_id")) >= str(ticket["ticket_id"]):
            continue
        if (opened - other_opened).total_seconds() > DUPLICATE_WINDOW_SECONDS:
            continue
        candidates.append((other_opened, str(other.get("ticket_id"))))
    if candidates:
        candidates.sort()
        return {**base, "decision": "duplicate", "priority": tier, "link": candidates[0][1]}

    if ticket["customer_id"] in vips:
        return {**base, "decision": "vip_priority", "priority": more_severe(tier, "P2")}

    return {**base, "decision": "routine", "priority": tier}


def triage(tickets: list[dict], vips: set[str]) -> list[dict]:
    decisions = [decision(ticket, tickets, vips) for ticket in tickets]
    decisions.sort(key=lambda item: str(item["ticket_id"]))
    return decisions


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: triage.py <tickets.jsonl>", file=sys.stderr)
        return 2
    path = Path(argv[1])
    tickets = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                tickets.append(json.loads(line))
    vips = load_vips(Path(__file__).resolve().with_name("vips.txt"))
    for item in triage(tickets, vips):
        print(json.dumps(item, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
