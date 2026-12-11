# Design notes

The tradeoffs behind the environment, written while building it, because the reasoning is the part that is worth defending later.

## What the task actually is

A dispatcher has a set of tickets and three queues. Each queue is a single machine: it works one ticket at a time, in the order the tickets were handed to it. Each ticket has an effort in hours and an SLA deadline expressed as an hour of the day. Each queue has a capacity, which is the hour of the day at which it stops. The dispatcher's whole job is to decide which ticket goes to which queue, in which order.

That is a scheduling problem with a human-shaped interface. Small enough to reason about completely, real enough that ordering mistakes cost something measurable.

## Decisions and why

**Routing is instantaneous; work is what takes time.** The first version advanced a clock by one hour per dispatch decision, to model deliberation. That was wrong, and it took one run to see it: with twelve decisions and a ten-hour day, the clock ate the day before the work did, and no policy could route twelve tickets at all. Dispatch decisions in the real world are seconds, not hours. The clock was removed, and time now comes only from the work itself.

**Queues are single machines, not pools.** A pool would let a queue run two tickets in parallel, which makes lateness a function of queue depth and hides ordering errors. One machine per queue makes the cost of a bad order immediate and visible.

**Capacity is an absolute hour, not a budget.** `Queue("billing", 10)` means billing is done at hour 10, so a ticket that would finish at 11 is infeasible and the environment rejects it. A per-queue hour budget would let a queue finish at hour 40 and still look fine. Absolute time keeps the SLA comparison honest.

**Infeasible moves are rejected, not penalised.** A rejected action leaves the state untouched and returns a reason. This keeps the environment a pure function of the accepted action sequence, which is what makes runs reproducible and the scorer simple. The cost: an agent can loop on a rejected action without penalty. That is a real limitation, and the fix is a step budget in the wrapper, not a change here.

**The scorer is a weighted sum with three terms.** Unrouted work costs most (10), because work that never happened is worse than work that happened late. Lateness costs 4 an hour. An inversion costs 1, because it is a leading indicator: an inversion is a ticket that will be late if the queue is busy, and it is cheap to detect without waiting for the queue to actually run.

The ratios are the design decision. The scale is not: the first weights were three times heavier and the generator showed why that fails. On an instance 35% over capacity, four tickets cannot be routed by anyone, which is 80 points under the old weights before a single SLA is missed. Every policy scored zero, so the score stopped separating good routing from bad exactly where the comparison mattered most. The weights were rebased by a factor of three, the clamp stayed, and a raw `penalty` is now in the report so the components are visible even when the score bottoms out.

**Inversions are counted per pair inside a queue.** For every pair of tickets in the same queue where the later-dispatched one has the tighter deadline, that is one inversion. This is deliberately local: it does not care about other queues, and it does not try to model fairness. It catches the specific mistake of pushing a loose ticket ahead of a tight one.

**The score is clamped at zero.** A run can be worse than worthless, and negative scores make averaging across instances confusing. The clamp hides how bad the worst runs are, so the report carries the raw counters alongside the score.

**Worst-first is shipped as a policy, not hidden in a test.** `latest_deadline_first` exists so the scorer's discrimination is visible in one command rather than asserted in a comment. If a change to the scorer ever makes worst-first score well, that is a bug and it shows up immediately.

## The trajectory format and the gate

**Actions are stored, not outcomes.** A file holds the instance name and the ordered list of ticket-to-queue decisions, plus the report the scorer produced. Storing the decisions means the file can be replayed from scratch, so a later change to the scorer or the environment shows up as a disagreement instead of passing silently. Storing only the score would have been smaller and useless.

**Verification is replay, not trust.** `verify` re-runs the actions and compares every counter. A hand-edited score fails, a dropped action fails, a duplicated action fails at replay because the environment rejects it. The environment's rejection rules do the integrity work here, which is why they had to be strict in the first place.

**The floor is a number in CI, not a policy.** `--min-score 40` is the weakest run currently in the repository, rounded to the nearest defensible number. It is a regression floor, not a target: it stops a change from making the recorded runs worse without anyone noticing, and it says nothing about what a good score is.

**No signatures, no hashes.** The gate answers "is this file internally consistent and good enough", not "who made it". Signing would add key management for a threat nobody here faces.

## The generator and the sweep

**Seeded, not random.** `generate(seed, ...)` returns the same instance for the same seed and parameters, which is what lets a generated instance be recorded in a trajectory and replayed months later. An unseeded generator would have made the gate unable to verify anything it did not just produce.

**Parameters are explicit and validated.** Tickets, queues, horizon and load, where load is total effort divided by total capacity. Impossible combinations raise immediately with the numbers in the message: asking for 32 hours of work over 8 tickets of at most 3 hours each is a caller error, not something to silently reshape.

**Load above 1.0 on purpose.** The default is 1.35, so the day cannot hold the work and every policy has to give something up. That is the regime where ordering decisions have consequences. At a load of 0.7 every reasonable policy ties, which teaches nothing.

**The sweep reports mean, median, best, worst and wins.** Mean alone hides a policy that wins big on a few instances and collapses on the rest. Wins alone hides how badly it loses. All five together make the claim checkable: earliest deadline first wins nineteen of twenty and never scores worse than 4.

**What the sweep does not prove.** Three scripted policies is not a benchmark, and the fact that EDF beats severity-first says nothing about a language model. It says the harness discriminates, which is the precondition for putting a model in it.

## The planner

**Beam over full plans, not one move at a time.** The first version chose one action per step: try every legal action, finish each with EDF, take the best. On `steady` it scored 90 where EDF scored 100, because every action's projection tied at 100, so the choice among them was arbitrary and it eventually walked into a state where the last ticket fitted nowhere. A projection that saturates carries no signal. The version that shipped keeps whole partial plans, expands them level by level, and at the end picks by the score the plan actually achieved rather than by its estimate.

**The estimate is a greedy completion.** Every partial plan is finished with EDF and scored, which is cheap and uses the same scorer as the gate. A learned value function would be a different project.

**Width three.** Wide enough to keep an alternative alive when the greedy completion is misleading, narrow enough that twenty instances take under two seconds. Wider beams are a knob, not a claim: nothing here says width three is optimal.

**What the win means and does not.** The planner optimizes the scorer, so beating a rule-based policy on that scorer is expected. The interesting numbers are the size of the gap, the cost per instance, and the fact that its worst instance is far better than EDF's worst, which suggests the rule collapses on specific shapes rather than being uniformly a bit worse.

## The demo page

**Generated, never hand-written.** The schedules and scores in the page come from running the real policies and the real scorer. A second implementation of the scoring logic in JavaScript would have been more interactive and would eventually have disagreed with the Python, silently. The browser only animates what Python computed, and a test fails the build when the checked-in page stops matching a fresh render.

**One file, no network.** No fonts, no CDN, no framework. It opens from a cloned repository by double-clicking it, which is the lowest possible bar for a stranger.

**Static timeline rather than an animation.** Time runs left to right, each queue is a row, a block is a ticket, colour is SLA status. That is readable in one glance, and the optional playback is a small extra rather than the only way to see anything.

## Alternatives I considered and dropped

- **A web app with a backend.** It would have let a stranger submit their own schedule, and it would have needed hosting, a server, and someone to keep it running. A generated static page is the honest version of the same idea at this stage.
- **A gridworld.** Easier to visualise, but the scoring would have been distance and steps, and I would have learned nothing about task specification.
- **Random instance generation from day one.** Tempting, and it hides the real problem: I could not say what makes an instance hard. Fixed instances first, generator later, once load and deadline tightness were the knobs I actually wanted. That is what day three added.
- **A language model in the loop.** Not yet. The environment had to be worth putting a model into, and a model would have masked whether the scorer was measuring anything. The baselines had to disagree with each other first, and the planner now sets the bar a model would have to beat.

## What would make this wrong

- If the queues were not comparable in effort (a billing hour costing more than a technical hour), a single capacity number would be a lie.
- If tickets had dependencies, the whole ordering story changes and inversions stop being a useful signal.
- If the day had shift boundaries, absolute capacity hours would need to become intervals.
- If the scorer's weights change, every recorded run becomes stale at once. That is intended, and it is also the reason the floor is low: the gate should catch regressions, not force a rewrite of the baselines every time a weight is tuned.

None of those are true in the two shipped instances, and all three are the next things to break on purpose.
