# agent-task-env

A small, deterministic environment for ticket routing, a scorer that says how badly a run went, and three scripted baselines to compare against. Standard library only, no API keys, no network.

The question it answers: given more support tickets than a day can hold, which order and which queue is actually better, and by how much?

## Run it

```
python3 -m agent_task_env --instance steady --policy all
```

That prints the schedule each policy produced, the score for each, and which one won. Nothing to install.

```
python3 -m agent_task_env --instance surge --policy edf
python3 -m agent_task_env --instance surge --policy all --json
python3 -m unittest discover -s tests -t .
```

## What is in the box

- `agent_task_env/models.py` — `Ticket`, `Queue`, `Instance`. A ticket has a severity, an effort in hours, and an SLA deadline (an hour of the day). A queue has a capacity (the hour at which it stops working).
- `agent_task_env/env.py` — `TicketQueueEnv`. The agent routes one ticket to one queue per step. A queue works through its tickets back to back, so the order inside a queue decides who starts first. Impossible moves (duplicate, unknown ticket, overflowing a queue) are rejected and change nothing.
- `agent_task_env/scoring.py` — `score(instance, assignments)`. Three things cost points: a ticket left unrouted (20), an hour past an SLA (8), a priority inversion (2). Nothing in the scorer looks at how the run was produced.
- `agent_task_env/policies.py` — earliest deadline first, severity first, and worst first (loosest deadline out the door first, kept as the control).
- `agent_task_env/data.py` — two fixed instances, described below. Every ticket is invented.

## The two instances

| instance | queues | capacity | tickets | effort | what it tests |
| --- | --- | --- | --- | --- | --- |
| `steady` | 3 | 30h | 12 | 21h | everything fits, so a clean run is possible |
| `surge` | 3 | 24h | 16 | 29h | more work than the day holds, so something must be dropped |

Current scores:

| instance | edf | severity | latest-deadline-first |
| --- | --- | --- | --- |
| `steady` | 100 | 100 | 0 |
| `surge` | 40 | 6 | 0 |

On `surge`, earliest deadline first drops the three loosest tickets and keeps every SLA it committed to. Severity first spends its capacity on old high-severity tickets and drops four, including one that was still comfortably inside its SLA. Worst first is there to prove the scorer has teeth: same tickets, same queues, near-zero score.

## Why it exists

I am learning agent engineering by building one harness and growing it, rather than collecting tutorials. Step one is the part everyone skips: a task with a definition of done that is not a vibe. This repo is the environment and the checker. The next steps are a harder instance generator, a recorded trajectory format, and a CI gate that scores a submitted trajectory on every pull request.

## Limits, stated plainly

- Single day, no release times, no skills matching. A ticket can go to any queue.
- The scorer is a weighted sum with hand-picked weights, not a learned reward. The weights are constants at the top of `scoring.py` and they are arguable.
- Three scripted baselines is not a benchmark. There is no claim here about how any model performs.
- The instances are tiny on purpose. If a policy cannot do the right thing on twelve tickets, a bigger instance will not tell you anything useful.

## Licence

MIT. See `LICENSE`.
