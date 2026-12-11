# agent-task-env

A small, deterministic environment for ticket routing, a scorer that says how badly a run went, and three scripted baselines to compare against. Standard library only, no API keys, no network.

The question it answers: given more support tickets than a day can hold, which order and which queue is actually better, and by how much?

## Run it

```
python3 -m agent_task_env --instance steady --policy all
```

That prints the schedule each policy produced, the score for each, and which one won. Nothing to install.

```
python3 -m agent_task_env run --instance surge --policy edf
python3 -m agent_task_env run --instance surge --policy all --json
python3 -m agent_task_env record --instance surge --policy edf --out runs/surge-edf.json
python3 -m agent_task_env eval runs/*.json --min-score 50
python3 -m agent_task_env sweep --seeds 20
python3 -m unittest discover -s tests -t .
```

With no subcommand, `run` is assumed, so the shortest form still works.

## What is in the box

- `agent_task_env/models.py` — `Ticket`, `Queue`, `Instance`. A ticket has a severity, an effort in hours, and an SLA deadline (an hour of the day). A queue has a capacity (the hour at which it stops working).
- `agent_task_env/env.py` — `TicketQueueEnv`. The agent routes one ticket to one queue per step. A queue works through its tickets back to back, so the order inside a queue decides who starts first. Impossible moves (duplicate, unknown ticket, overflowing a queue) are rejected and change nothing.
- `agent_task_env/scoring.py` — `score(instance, assignments)`. Three things cost points: a ticket left unrouted (20), an hour past an SLA (8), a priority inversion (2). Nothing in the scorer looks at how the run was produced.
- `agent_task_env/policies.py` — earliest deadline first, severity first, and worst first (loosest deadline out the door first, kept as the control).
- `agent_task_env/data.py` — the fixed instances, described below. Every ticket is invented.
- `agent_task_env/generator.py` — seeded instances, so a comparison can run over twenty of them instead of two.
- `agent_task_env/benchmark.py` — a sweep: every policy on every seed, aggregated.
- `agent_task_env/trajectory.py` — a recorded run: instance, actions in order, and the report the scorer produced. Replaying the actions must reproduce the report exactly.
- `agent_task_env/evaluate.py` — the gate. A stored run fails if it cannot be replayed, if its stored report disagrees with a fresh replay, or if it scores below the floor.
- `runs/` — the checked-in baseline runs that CI gates.

## The instances

| instance | queues | capacity | tickets | effort | load | what it tests |
| --- | --- | --- | --- | --- | --- | --- |
| `steady` | 3 | 30h | 12 | 21h | 0.70 | everything fits, so a clean run is possible |
| `surge` | 3 | 24h | 16 | 29h | 1.21 | more work than the day holds, so something must be dropped |
| `hard` | 3 | 24h | 16 | 32h | 1.33 | generated from a fixed seed; no scripted policy finishes it cleanly |

Current scores:

| instance | edf | severity | latest-deadline-first |
| --- | --- | --- | --- |
| `steady` | 100 | 100 | 45 |
| `surge` | 70 | 53 | 30 |
| `hard` | 52 | 33 | 12 |

On `surge`, earliest deadline first drops the three loosest tickets and keeps every SLA it committed to. Severity first spends its capacity on old high-severity tickets and drops four, including one that was still comfortably inside its SLA. Worst first is there to prove the scorer has teeth.

## Across twenty instances

Two instances prove nothing on their own. The sweep generates twenty from seeds and scores every policy on every one:

```
python3 -m agent_task_env sweep --seeds 20
```

```
policy                     mean  median  best  worst  wins
edf                        44.8    46.0    66      4    19
severity                   19.4    16.5    60      0     1
latest-deadline-first       3.5     0.0    23      0     0
```

Earliest deadline first wins nineteen of twenty. Severity first has one lucky instance in it, where it beat EDF, which is exactly the reason a single instance is not evidence. Worst first never wins.

The same command with `--seeds 5` or `--load 1.0` or `--tickets 24` regenerates everything; the numbers above are reproducible from the seeds alone.

## The eval gate

A score in a README is a claim. `runs/*.json` is the evidence: for each baseline, the instance, the actions in order, and the report. `eval` replays the actions, re-scores the result and fails the file if any of it disagrees.

```
python3 -m agent_task_env eval runs/*.json --min-score 50
```

Three things make a file fail:

- it does not replay: an action was rejected on replay, so the record is wrong
- it is dishonest: a stored counter or score differs from a fresh replay
- it is too weak: the score is under the floor, which is 50 in CI

There are three recorded runs, one per instance, and the gate caught a real regression on day three: rebasing the scorer's weights changed every score, and all three files failed until they were re-recorded. That is the gate earning its place rather than being decoration.

CI runs this on every push, so changing the scorer or the environment immediately shows which recorded runs are now stale or worse. That is the point: the numbers cannot quietly drift.

## Why it exists

I am learning agent engineering by building one harness and growing it, rather than collecting tutorials. Step one is the part everyone skips: a task with a definition of done that is not a vibe. This repo is the environment, the checker, the gate that keeps the checker honest, and enough generated instances that the numbers mean something. The next step is putting a model in the loop, now that the harness can tell a good run from a bad one.

## Limits, stated plainly

- Single day, no release times, no skills matching. A ticket can go to any queue. Generated instances inherit all of that.
- The scorer is a weighted sum with hand-picked weights, not a learned reward. The weights are constants at the top of `scoring.py`, they have been rebased once already, and they are arguable.
- The sweep compares three scripted policies. It says nothing about how a language model would do, and it is not a leaderboard.
- Three scripted baselines is not a benchmark. There is no claim here about how any model performs.
- The gate checks replay and a score floor. It does not sign files or prove who produced them, so a determined person could record a run honestly and still cherry-pick which runs to commit.
- The instances are tiny on purpose. If a policy cannot do the right thing on twelve tickets, a bigger instance will not tell you anything useful.

## Licence

MIT. See `LICENSE`.
