# Build log

## 2026-12-11 — day 1: environment and scorer

What I built: the ticket-routing environment, the scorer, three scripted baselines, two fixed instances, eighteen tests, and CI.

What broke:

1. **The first model could not route its own day.** I advanced a clock by one hour per dispatch decision. Twelve decisions took twelve hours, the day was ten hours long, and the best policy left two tickets unrouted on the instance that was supposed to be easy. The score said 60 on a day with capacity to spare. The bug was the model, not the policy: deliberation does not take an hour. Removed the clock, reran, clean run.
2. **A test assumed every ticket fits.** `test_done_only_when_every_ticket_is_routed` pushed all twelve tickets into whichever queue and expected the environment to be done. It was not, because the naive loop overflowed capacity and the environment correctly rejected the overflow. The test was wrong and the environment was right, which is the good direction for that surprise. Rewrote it to assert the actual contract: not done while tickets are open, done after a policy routes them all.
3. **Ties made the schedule look random until I fixed the sort key.** Two queues free at the same hour meant the choice depended on dictionary order. Adding the queue id as a tiebreaker made the run reproducible, which matters because every later comparison depends on it.

How I tested it: eighteen unit tests over the environment contract (state changes, rejected moves, capacity, independence between queues), the scorer (clean run, one missing ticket costing exactly one penalty, one inversion counted once, clamping, and that scoring ignores how the run was produced), and the policies (feasibility of every emitted schedule, and that good ordering beats bad ordering on both instances).

What I would change: the scorer weights are guesses. The next honest step is not a fourth policy, it is a harder instance generator so the weights can be tested against something the baselines do not already solve.
