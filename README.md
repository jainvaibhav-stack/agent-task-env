# agent-task-env

A deterministic environment for ticket routing, a scorer that says how badly a run went, and a replay gate that fails when a stored number stops matching the code. Standard library only: no API keys, no network, nothing to install.

**See it running: https://jainvaibhav-stack.github.io/agent-task-env/** — every policy's real schedule for the three instances, drawn from the recorded runs. No build step.

The question it answers: given more support tickets than a day can hold, which order and which queue is actually better, and by how much?

Check it in two commands:

```bash
git clone https://github.com/jainvaibhav-stack/agent-task-env && cd agent-task-env
python3 -m agent_task_env --instance steady --policy all    # each policy's schedule and score
python3 -m agent_task_env eval runs/*.json --min-score 50   # replay the five stored runs
```

The first prints what each policy did and which one won. The second replays the stored runs and fails if any number disagrees with a fresh replay. That is the point of the repo: a score in a README is a claim, and `runs/` is the evidence.

Who it is for: anyone testing an agent that has to decide under a deadline, and anyone who wants a small environment they can read in one sitting.

`bench/` holds a pinned 15-task slice of Terminal-Bench 4.1 and the script that runs it; see `bench/README.md`. The `BUILDLOG.md` records what broke each day.

## Every command

```
python3 -m agent_task_env --instance steady --policy all
```

That prints the schedule each policy produced, the score for each, and which one won. Nothing to install.

```
python3 -m agent_task_env run --instance surge --policy edf
python3 -m agent_task_env run --instance surge --policy all --json
python3 -m agent_task_env record --instance surge --policy edf --out runs/surge-edf.json
python3 -m agent_task_env eval runs/*.json --min-score 50
python3 -m agent_task_env run --instance hard --policy beam
python3 -m agent_task_env sweep --seeds 20
python3 -m unittest discover -s tests -t .
```

With no subcommand, `run` is assumed, so the shortest form still works.

## See it without installing anything

`demo/index.html` is a single self-contained page: no network, no build step, no dependencies. Open it in a browser, or see it hosted at https://jainvaibhav-stack.github.io/agent-task-env/, which serves `demo/` on every push to `main`.

It shows every policy's real schedule for the three instances as a timeline per queue, green where the SLA was met and red where it was missed, with the unrouted tickets named. Press "Replay the day" to watch the queues fill up.

The page is generated, not hand-written:

```
python3 -m agent_task_env demo --out demo/index.html
```

Nothing in the browser recomputes a score. The schedules and scores are computed by the Python code and rendered into the page, and a test fails if the checked-in page stops matching a fresh render, so the demo cannot drift away from what the code actually does.

## What is in the box

- `agent_task_env/models.py` — `Ticket`, `Queue`, `Instance`. A ticket has a severity, an effort in hours, and an SLA deadline (an hour of the day). A queue has a capacity (the hour at which it stops working).
- `agent_task_env/env.py` — `TicketQueueEnv`. The agent routes one ticket to one queue per step. A queue works through its tickets back to back, so the order inside a queue decides who starts first. Impossible moves (duplicate, unknown ticket, overflowing a queue) are rejected and change nothing.
- `agent_task_env/scoring.py` — `score(instance, assignments)`. Three things cost points: a ticket left unrouted (20), an hour past an SLA (8), a priority inversion (2). Nothing in the scorer looks at how the run was produced.
- `agent_task_env/policies.py` — earliest deadline first, severity first, and worst first (loosest deadline out the door first, kept as the control).
- `agent_task_env/planner.py` — a beam search that keeps a few partial plans alive, scores each by finishing the rest greedily, and keeps the plan that actually scored best.
- `agent_task_env/data.py` — the fixed instances, described below. Every ticket is invented.
- `agent_task_env/generator.py` — seeded instances, so a comparison can run over twenty of them instead of two.
- `agent_task_env/benchmark.py` — a sweep: every policy on every seed, aggregated.
- `agent_task_env/trajectory.py` — a recorded run: instance, actions in order, and the report the scorer produced. Replaying the actions must reproduce the report exactly.
- `agent_task_env/evaluate.py` — the gate. A stored run fails if it cannot be replayed, if its stored report disagrees with a fresh replay, or if it scores below the floor.
- `runs/` — the checked-in baseline runs that CI gates.
- `agent_task_env/render.py` — writes the demo page from real runs.
- `demo/index.html` — the generated page, checked in so Pages can serve it.

## The instances

| instance | queues | capacity | tickets | effort | load | what it tests |
| --- | --- | --- | --- | --- | --- | --- |
| `steady` | 3 | 30h | 12 | 21h | 0.70 | everything fits, so a clean run is possible |
| `surge` | 3 | 24h | 16 | 29h | 1.21 | more work than the day holds, so something must be dropped |
| `hard` | 3 | 24h | 16 | 32h | 1.33 | generated from a fixed seed; no scripted policy finishes it cleanly |

Current scores:

| instance | edf | severity | latest-deadline-first | beam |
| --- | --- | --- | --- | --- |
| `steady` | 100 | 100 | 45 | 100 |
| `surge` | 70 | 53 | 30 | 80 |
| `hard` | 52 | 33 | 12 | 65 |

On `surge`, earliest deadline first drops the three loosest tickets and keeps every SLA it committed to. Severity first spends its capacity on old high-severity tickets and drops four, including one that was still comfortably inside its SLA. Worst first is there to prove the scorer has teeth.

## Across twenty instances

Two instances prove nothing on their own. The sweep generates twenty from seeds and scores every policy on every one:

```
python3 -m agent_task_env sweep --seeds 20
```

```
policy                     mean  median  best  worst  wins
beam                       55.5    56.5    68     40    20
edf                        44.8    46.0    66      4     6
severity                   19.4    16.5    60      0     0
latest-deadline-first       3.5     0.0    23      0     0
```

`wins` counts every policy that was (joint) best on an instance, so the column adds up to more than twenty when policies tie.

The planner beats earliest deadline first on fourteen of twenty, ties on six, and is never worse. Its worst instance is 40, where EDF's worst is 4: the gain is not only on average, it is mostly on the instances where the rule-based approach collapses.

## The planner, and what its win means

The beam search tries actions, keeps the best few partial plans, and finishes each one greedily to estimate it. The objective it optimizes is the scorer.

That makes the comparison worth stating precisely: beating EDF is not a discovery, because the planner optimizes the exact function the comparison measures. What the numbers show is the size of the gap (44.8 to 55.5 across twenty instances), the cost (about 0.08 seconds per instance), and where the gap comes from. It does not show that planning is smarter than a rule in general, and it does not guarantee the planner is never worse: it was never worse on these twenty, which is not the same thing.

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

There are five recorded runs: EDF on each of the three instances, and the planner on `surge` and `hard`. The gate caught a real regression on day three: rebasing the scorer's weights changed every score, and the recorded runs failed until they were re-recorded. That is the gate earning its place rather than being decoration.

CI runs this on every push, so changing the scorer or the environment immediately shows which recorded runs are now stale or worse. That is the point: the numbers cannot quietly drift.

## Why it exists

I am learning agent engineering by building one harness and growing it, rather than collecting tutorials. Step one is the part everyone skips: a task with a definition of done that is not a vibe. This repo is the environment, the checker, the gate that keeps the checker honest, and enough generated instances that the numbers mean something. The next step is putting a model in the loop, now that the harness can tell a good run from a bad one.

## Limits, stated plainly

- Single day, no release times, no skills matching. A ticket can go to any queue. Generated instances inherit all of that.
- The scorer is a weighted sum with hand-picked weights, not a learned reward. The weights are constants at the top of `scoring.py`, they have been rebased once already, and they are arguable.
- The sweep compares three scripted policies. It says nothing about how a language model would do, and it is not a leaderboard.
- Three scripted baselines and one planner is not a benchmark. There is no claim here about how a language model performs.
- The gate checks replay and a score floor. It does not sign files or prove who produced them, so a determined person could record a run honestly and still cherry-pick which runs to commit.
- The instances are tiny on purpose. If a policy cannot do the right thing on twelve tickets, a bigger instance will not tell you anything useful.

## Licence

MIT. See `LICENSE`.
