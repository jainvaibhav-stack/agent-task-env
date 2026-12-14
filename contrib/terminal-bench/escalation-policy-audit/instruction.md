The support queue export at /app/tickets.jsonl was triaged by /app/triage.py, a first pass written quickly against the escalation policy in /app/policy.md. Its decisions are wrong on many tickets.

Rewrite /app/triage.py so that it applies /app/policy.md exactly.

Requirements:

- /app/triage.py takes one argument: the path to a tickets JSONL file. It reads that file and writes one JSON object per line to stdout, one line per input ticket, sorted by ticket_id ascending (plain string comparison).
- Each output object has exactly these keys: ticket_id, decision, priority, reason, link.
  - decision is one of escalate_security, needs_human, manager_review, breach, duplicate, vip_priority, routine.
  - priority is the tier string (P1 to P4) for every decision except needs_human, where it is null.
  - reason is an empty string except for needs_human, where it is missing_field:<field> or timestamp_order.
  - link is the ticket_id of the duplicate's original ticket, otherwise null.
- /app/policy.md is the only authority on the rules, their precedence, the response windows, the timestamp handling and the duplicate window. Where the current /app/triage.py disagrees with the policy, the policy wins.
- /app/vips.txt holds the VIP customer ids. Keep it at that path and keep reading it from there; do not inline the list into the script. Your script and that file are collected together, so resolve the file relative to the script's own directory, not the current working directory.
- /app/dev_expected.jsonl holds the correct decisions for the first 120 tickets of /app/tickets.jsonl. Use it to check your work. The remaining 180 tickets are unlabelled and the graded tickets are a separate set you have not seen, so fitting the visible data is not enough.
- Use only the Python standard library. Do not read the network.

You have 14400 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
