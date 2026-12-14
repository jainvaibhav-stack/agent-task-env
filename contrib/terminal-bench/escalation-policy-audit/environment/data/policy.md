# Support escalation policy v3.2

This policy applies to one ticket export at a time. Every ticket is decided independently, except the duplicate rule, which looks at the other tickets in the same export.

## Required fields

ticket_id, customer_id, thread_id, opened_at, first_response_at, tier, subject, body

A ticket that is missing any of these, or whose value is null, is needs_human. The reason names the first missing field in the order listed above, as missing_field:<field>.

## Timestamps

opened_at and first_response_at are ISO 8601 timestamps that carry a UTC offset. Convert both to UTC before comparing them. The response gap is first_response_at minus opened_at.

If the response gap is negative, the ticket is needs_human with reason timestamp_order.

## What counts as earlier

One ticket is earlier than another when its opened_at is strictly before the other's. If two tickets share the same opened_at, the one with the smaller ticket_id is the earlier one. File order does not decide this.

## Rules, in precedence order

The first rule that matches decides the ticket. Later rules are not consulted.

1. SECURITY: the subject or the body contains, case-insensitively, any of these strings: breach, phishing, ransomware, credential, unauthorized access, data leak. Decision escalate_security, priority P1.
2. NEEDS_HUMAN: a required field is missing or null, or the response gap is negative. Decision needs_human, priority null.
3. MANAGER_REVIEW: refund_amount is a number greater than 500.00. Decision manager_review, priority is the more severe of the ticket's tier and P2.
4. BREACH: the response gap is greater than the tier's response window. Decision breach, priority is the ticket's tier. Windows: P1 one hour, P2 four hours, P3 twenty-four hours, P4 seventy-two hours. A gap exactly equal to the window is not a breach.
5. DUPLICATE: some earlier ticket in the same export has the same customer_id and the same thread_id, and its opened_at is at most 24 hours before this ticket's opened_at, that boundary included. Decision duplicate, priority is the ticket's tier, link is the ticket_id of the earliest such earlier ticket.
6. VIP: the customer_id appears in vips.txt. Decision vip_priority, priority is the more severe of the ticket's tier and P2.
7. Otherwise the decision is routine, with the ticket's tier as its priority.

## Severity order

P1 is the most severe, then P2, P3, P4. "The more severe of X and Y" means whichever of the two is closer to P1.

## Output

One JSON object per line on stdout, sorted by ticket_id ascending as plain strings, with exactly the keys ticket_id, decision, priority, reason, link. priority is null for needs_human. reason is an empty string unless the decision is needs_human. link is null unless the decision is duplicate.
