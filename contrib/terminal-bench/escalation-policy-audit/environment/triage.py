#!/usr/bin/env python3
"""First pass at the escalation policy. Known to be rough; see /app/policy.md."""
import json
import sys
from datetime import datetime
from pathlib import Path

SECURITY_TERMS = ("breach", "phishing", "ransomware", "credential", "data leak")
RESPONSE_WINDOW_HOURS = {"P1": 1, "P2": 4, "P3": 24, "P4": 72}
DUPLICATE_WINDOW_HOURS = 24


def load_vips(path):
    try:
        return {line.strip() for line in Path(path).read_text().splitlines() if line.strip()}
    except FileNotFoundError:
        return set()


def parse(value):
    if not isinstance(value, str):
        return None
    return datetime.fromisoformat(value).replace(tzinfo=None)


def decide(ticket, tickets, vips):
    row = {"ticket_id": ticket.get("ticket_id"), "decision": "routine", "priority": ticket.get("tier"),
           "reason": "", "link": None}

    opened = parse(ticket.get("opened_at"))
    first = parse(ticket.get("first_response_at"))
    gap_hours = ((first - opened).total_seconds() / 3600.0) if (opened and first) else 0.0
    tier = ticket.get("tier")

    if gap_hours > RESPONSE_WINDOW_HOURS.get(tier, 24):
        row["decision"] = "breach"
        return row

    text = ((ticket.get("subject") or "") + " " + (ticket.get("body") or "")).lower()
    for term in SECURITY_TERMS:
        if term in text:
            row["decision"] = "escalate_security"
            row["priority"] = "P1"
            return row

    if ticket.get("refund_amount") is not None and ticket["refund_amount"] >= 500:
        row["decision"] = "manager_review"
        return row

    for other in tickets:
        if other.get("customer_id") != ticket.get("customer_id"):
            continue
        other_opened = parse(other.get("opened_at"))
        if other_opened is None or opened is None or other_opened >= opened:
            continue
        if (opened - other_opened).total_seconds() / 3600.0 < DUPLICATE_WINDOW_HOURS:
            row["decision"] = "duplicate"
            row["link"] = other.get("ticket_id")

    if row["decision"] == "duplicate":
        return row

    if ticket.get("customer_id") in vips:
        row["decision"] = "vip_priority"
        return row

    return row


def main(argv):
    path = Path(argv[1])
    tickets = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    vips = load_vips(Path(__file__).with_name("vips.txt"))
    tickets = sorted(tickets, key=lambda item: item.get("opened_at") or "")
    rows = [decide(ticket, tickets, vips) for ticket in tickets]
    for row in rows:
        print(json.dumps(row, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
