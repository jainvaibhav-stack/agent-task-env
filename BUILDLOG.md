# Build log

## 2026-12-11 — day 1: environment and scorer

What I built: the ticket-routing environment, the scorer, three scripted baselines, two fixed instances, eighteen tests, and CI.

What broke:

1. **The first model could not route its own day.** I advanced a clock by one hour per dispatch decision. Twelve decisions took twelve hours, the day was ten hours long, and the best policy left two tickets unrouted on the instance that was supposed to be easy. The score said 60 on a day with capacity to spare. The bug was the model, not the policy: deliberation does not take an hour. Removed the clock, reran, clean run.
2. **A test assumed every ticket fits.** `test_done_only_when_every_ticket_is_routed` pushed all twelve tickets into whichever queue and expected the environment to be done. It was not, because the naive loop overflowed capacity and the environment correctly rejected the overflow. The test was wrong and the environment was right, which is the good direction for that surprise. Rewrote it to assert the actual contract: not done while tickets are open, done after a policy routes them all.
3. **Ties made the schedule look random until I fixed the sort key.** Two queues free at the same hour meant the choice depended on dictionary order. Adding the queue id as a tiebreaker made the run reproducible, which matters because every later comparison depends on it.

How I tested it: eighteen unit tests over the environment contract (state changes, rejected moves, capacity, independence between queues), the scorer (clean run, one missing ticket costing exactly one penalty, one inversion counted once, clamping, and that scoring ignores how the run was produced), and the policies (feasibility of every emitted schedule, and that good ordering beats bad ordering on both instances).

What I would change: the scorer weights are guesses. The next honest step is not a fourth policy, it is a harder instance generator so the weights can be tested against something the baselines do not already solve.

## 2026-12-11 — day 2: trajectories and the eval gate

What I built: a recorded-run format, a replay and verification step, a gate command that fails a stale or dishonest run, two checked-in baseline runs, and a CI step that gates them on every push.

What broke:

1. **The CLI change nearly broke the command in the README.** Adding subcommands made argparse require one, so `python3 -m agent_task_env --instance steady --policy all` stopped working, and that exact line is the first thing anyone runs. Fixed by inserting `run` when the first argument is a flag. A test now pins it, because documentation that stops working is worse than no documentation.
2. **A verification test could pass for the wrong reason.** The tampered-score test only asserted that verification failed. It would also have passed if verification had failed for an unrelated reason. Changed it to assert the failure names the score, so the test proves the check it claims to prove.
3. **Dead code in the first draft.** A helper that returned the action list was written before `record` existed and never used. Deleted rather than left for later.

How I tested it: 39 tests. The new ones cover a record-read round trip, replay reproducing the exact schedule, a tampered score being caught, a missing action changing the result, a duplicate action being refused at replay, an unknown instance and a wrong format being refused, a missing file and malformed JSON being refused, the gate passing above the floor and failing below it, and the CLI returning the right exit code for both.

What I would change: the floor of 40 is the weakest run I have, which is not the same as a defensible bar. Once there is a harder instance, the floor should be set from what a good policy actually achieves on it, not from whatever currently passes.

## 2026-12-11 — day 3: generated instances, and the scorer that could not cope

What I built: a seeded instance generator with explicit parameters, a `hard` instance generated from a fixed seed, a sweep that compares every policy across twenty seeds, and the third recorded run in the gate.

What broke, and this is the important one:

1. **The score saturated exactly where the comparison mattered.** The generator's first run produced scores of 16, 0 and 0 on a loaded instance. Nothing was wrong with the policies: the old weights charged 20 points per unrouted ticket, and at a load of 1.35 no policy can route every ticket, so everyone started 60 to 80 points down and bottomed out at zero. The score had stopped telling good routing from bad. Rebased the weights by a factor of three, kept the ratios, added the raw penalty to the report so the components stay visible. Every recorded run then failed the gate, which is the gate doing its job, so all three were re-recorded and the floor was raised from 40 to 50.
2. **The generator accepted impossible parameters and then failed obscurely.** Asking for eight tickets with a default load of 1.35 means 32 hours of work in at most 24 hours of capacity. The first version produced a malformed instance. It now raises with the arithmetic in the message, and a test covers it.
3. **A test was pinned to a number that no longer meant what it did.** The clamp test asserted that worst-first scored zero on `steady`, which was true only under the old weights. Rewritten to build a deliberately hopeless instance instead of borrowing one whose score depends on a weight I might tune again.

How I tested it: 52 tests. New coverage for generator determinism, parameter validation, the hardness numbers, the fixed-seed `hard` instance, sweep reproducibility, that every seed is won by exactly one policy on average, and that EDF's mean beats the other two across ten seeds.

What I would change: the load parameter is the only difficulty knob I trust. Deadline tightness is currently whatever the seed gives, and the one instance where severity-first beat EDF is probably a deadline-tightness accident rather than a real strength. Making that a parameter, and sweeping it, is the honest next experiment.

## 2026-12-11 — day 4: the planner, and the projection that tied itself to death

What I built: an environment `clone`, a beam-search planner, a registry so the planner is a policy like any other, two more recorded runs, and tests that hold the claim up.

What broke:

1. **The first planner was worse than the rule it was supposed to beat.** Step-by-step look-ahead: try every legal action, finish it with EDF, take the best projected score. On `steady` it scored 90 against EDF's 100. The reason was not subtle once I printed the projections: every action projected 100, because EDF can clean up almost any opening move on a roomy instance. With all options tied, the choice was arbitrary, and one arbitrary path ended with a ticket that fitted nowhere. A saturated estimate is worse than no estimate, because it looks like information.
2. **The fix was to judge plans, not moves.** The beam now keeps whole partial plans, expands them level by level, and picks the final plan by the score it actually achieved. On the same instances it ties EDF at 100 on `steady` and beats it 80 to 70 on `surge` and 65 to 52 on `hard`.
3. **A tie-break statistic misled me for a minute.** `wins` counted every policy that was jointly best, so with ties it added up to more than the number of seeds. The number was right and the reading was wrong. Fixed the test to say what it means and the README to explain the column, rather than changing the metric to look tidier.

How I tested it: 61 tests. New coverage for clone independence, planner determinism, feasibility of every plan it emits, that its actions replay cleanly into a fresh environment, that it beats EDF on the generated instance, that it is never worse than EDF on ten seeds, and that its mean is better.

What I would change: width three is a guess. The honest next experiment is sweeping width and load together to find where planning stops paying for itself, which is a more useful thing to know than one more instance of it winning.

## 2026-12-11 — day 5: a page a stranger can open

What I built: a renderer that turns real runs into one self-contained HTML page, a `demo` command, the generated page checked in, a Pages workflow, and a drift test.

What broke:

1. **Every policy was labelled "best" on the instance where they all tie.** The badge fired whenever a policy matched the top score, and on `steady` three of them do. A label that appears three times is noise, so it now only appears when one policy is strictly best. With a single policy in the page it appears not at all, because being the only entry is not an achievement.
2. **The first page opened showing almost nothing.** Playback started at hour zero, which dimmed every block that had not started yet, so a stranger's first impression was a wall of grey. It now opens at the end of the day, fully drawn, and the button replays from the start.
3. **Queue labels were cut off.** A 34px column cannot hold "technical". Widened, and the hour axis moved to match.

How I tested it: 70 tests. New coverage that the page is a complete document, that rendering twice gives identical bytes, that every real score and every real ticket appears in the markup, that the page references nothing external except the repository link, that the horizon comes from the instance rather than a constant, and that the checked-in page still matches a fresh render.

What I would change: the page is a screenshot of a comparison, not a tool. The version worth having later lets someone drag a schedule and see the score change, and that needs the scorer in the browser, which is exactly the drift risk I avoided today. If it happens, it should happen once, with the Python scorer generating test vectors that the browser version must match.

## 2026-12-14 — day 6: a fixed slice, and two tasks that are not in it

What I built: `bench/slice-15.json`, a manifest that pins 15 named tasks from Terminal-Bench v4.1.0 before any run, `bench/README.md` with the oracle command and the one host decision it still needs, and two candidate tasks under `contrib/terminal-bench/` written in the upstream format.

What broke, or what is not proven yet:

1. **The slice had to be picked by a rule, not by taste.** The first pass I wrote chose tasks I liked the look of, which is exactly how a slice gets re-picked after a bad result. The manifest now states a mechanical rule and follows it: drop the three GPU tasks, drop multi-container tasks, drop anything over four CPUs, then one task per subcategory in alphabetical order against a fixed category quota. The rule produces 15 tasks from 47 eligible ones, and the same rule run again produces the same 15.
2. **The oracle pass has not run.** This machine has no Docker, so the 15 tasks have never been built or executed here. What is proven is that the harness installs, that the task list resolves, and that the command is written down; what is not proven is that the images build on the chosen host. The first oracle run is where that gets settled, and it is blocked on picking a host, not on work.
3. **Both contributed tasks pass their own verifier and fail it when broken.** That is the only claim I am making about them: the reference solution passes all six tests across the two tasks, the deliberately broken starting state fails all six, and the visible defect count (55 of 300 tickets; four defects across eight models) matches what the task text says. No Docker build, so no container has run them.

How I tested it: 6 tests across the two contributed tasks, run locally against a stand-in `/app`. `harbor lint` reports nothing on either task directory. Both tasks' expected outputs were generated by the reference implementation and checked in, so the verifier compares against a fixed file rather than recomputing the answer at grade time.

What I would change: the two tasks are honest but young. The escalation task's visible export labels only 120 of 300 tickets, and I do not yet know whether that is the right amount of help; the right amount is whatever makes the graded exports the deciding factor, and that is a question for the first few runs, not for now.
