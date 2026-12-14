# escalation-policy-audit

A support queue export has been triaged by a first-pass script that disagrees with the written escalation policy on 55 of its 300 tickets. The agent has to read the policy, work out where the script is wrong, and rewrite it so the policy holds on exports it has never seen.

## Difficulty explanation

The policy is short but its edge cases are dense: precedence between seven rules, UTC conversion across mixed offsets, three inclusive/exclusive boundaries, and duplicate chains that depend on an ordering the file itself does not express. A script that looks right on the labelled 120 tickets still fails on the graded exports, because the traps are concentrated in the interactions rather than in any single rule.

## Solution explanation

Read the policy as the only authority, treat the shipped script as a list of hypotheses rather than a base, and rebuild the decision function around the stated precedence order. The three things that decide the task are converting both timestamps to UTC before subtracting, respecting that the response window and the duplicate window are inclusive at different ends, and resolving duplicates against the whole export ordered by opened_at rather than by file order.

## Verification explanation

The verifier runs the submitted `/app/triage.py` on two exports the agent never sees: a 200-ticket export built the same way as the visible one, and a 27-ticket handcrafted export where every rule interaction appears at its boundary. Each decision object must match exactly on decision, priority, reason and link, and the output must be sorted and typed as the policy specifies.

## Relevant experience

Author to complete before submission: one to three sentences, in his own words, on the support-triage or operations work this task is drawn from.
