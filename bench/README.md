# bench: the fixed 15-task slice of Terminal-Bench

The slice is pinned in `slice-15.json` and was written before any run. Do not edit the task list in place; add a new manifest and note it in `BUILDLOG.md`.

Upstream at the time of writing: Terminal-Bench release v4.1.0, commit `4070d6cef56a7d20cb5dc98d5e10ada88a6b9440`, dataset `terminal-bench/terminal-bench-cpu@4.1.0`. The release has 66 tasks; 63 of them are CPU-only, and the three GPU tasks are named in the manifest.

## The command that runs the oracle pass

The oracle pass costs no model tokens. It runs the reference solution for each task, which measures whether the tasks and their verifiers work on the chosen host, and proves the harness runs end to end.

```
uv tool install harbor
harbor run -d terminal-bench/terminal-bench-cpu@4.1.0 -a oracle -k 1 -n 2 --env docker \
  -i photonic-waveguide-routing -i data-anonymization -i mvcc-lsm-compaction -i react-lead-form -i fin-saccr-rwa -i cargo-flight-dispatch -i production-planning -i atrx-vep-crispr -i foodstuff-beta-activity -i sound-change-cascade -i html-js-filter -i interleaved-vigenere -i batched-eval-parity -i layout-config-recreation -i cad-model
```

Substitute `--env daytona` for `--env docker` to run on Daytona instead. `-k` is samples per task, `-n` is concurrency, `-i` includes one named task and repeats.

## Where it runs: Daytona is the recommendation, pending his confirmation

Both options run the same command above with a different `--env`. The recommendation is Daytona, and it is a recommendation rather than a decision: he has not confirmed it.

1. Daytona, recommended. `--env daytona` with a `DAYTONA_API_KEY` in the environment. The account has 200 USD of free compute; this slice needs roughly 4 USD of it, so the free tier covers it. Nothing is charged. It costs him a sign-up and a key.
2. His machine. `--env docker`, Docker already installed and running. No spend. The cost is local: about 15 to 25 GB of image pulls, on a machine with 8 GB of memory, busy for an hour or two. That is the whole reason Daytona is the recommendation.

Nothing is rented until he confirms one. The oracle pass is free either way; the paid run that follows it is the part that spends money, and it waits for a separate go-ahead.

## After the oracle pass

If every task passes with the oracle, the next run swaps the agent and adds attempts:

```
harbor run -d terminal-bench/terminal-bench-cpu@4.1.0 -a claude-code -m <cheap-model> -k 3 -n 4 --env <host> \
  -i photonic-waveguide-routing -i data-anonymization -i mvcc-lsm-compaction -i react-lead-form -i fin-saccr-rwa -i cargo-flight-dispatch -i production-planning -i atrx-vep-crispr -i foodstuff-beta-activity -i sound-change-cascade -i html-js-filter -i interleaved-vigenere -i batched-eval-parity -i layout-config-recreation -i cad-model
```

That run is the one that spends tokens. Its result is reported as a fixed-slice number, never as a Terminal-Bench score, and the spread across the three attempts is reported next to the mean.

## The two contributed tasks are not in the slice

`contrib/terminal-bench/` holds two candidate tasks written in the same format, `escalation-policy-audit` and `score-provenance-audit`. They are not part of the slice and are not in the upstream dataset. Nothing has been opened upstream: no pull request, no issue, no comment.
