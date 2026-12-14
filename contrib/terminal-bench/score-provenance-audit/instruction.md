/app/runs holds one run file per model from the last evaluation round. /app/score.py is the scoring pipeline that produced /app/published_leaderboard.json, the numbers that have already gone out to the team.

The pipeline does not match /app/policy.md. Some published scores are wrong, and the ranking is wrong for at least one model.

Produce two files.

1. /app/score.py, rewritten so it implements /app/policy.md exactly. It must keep its command line: `python3 /app/score.py --runs <directory of run files> --out <output json path>`, writing the same schema the current script writes.

2. /app/audit.json, an audit of the published numbers, with exactly this shape:

{
  "models": [
    {"name": "<model>", "published": <float>, "corrected": <float>, "delta": <float>, "causes": ["<code>", ...]}
  ],
  "ranking_corrected": ["<model>", ...],
  "insufficient_coverage": ["<model>", ...]
}

- models is sorted by name ascending and covers every model in /app/runs.
- published is the score in /app/published_leaderboard.json, corrected is the score the policy produces, delta is corrected minus published, each rounded to 4 decimal places with the policy's rounding.
- causes lists, from the policy's defect vocabulary, the defects that explain this model's numbers. A defect belongs in the list only if it is the reason something changed; a model whose numbers are right has an empty list.
- ranking_corrected is the model names in the order the policy ranks them.
- insufficient_coverage lists the models the policy flags, sorted by name.

/app/policy.md defines the scoring rules, the defect vocabulary and how a cause is attributed. Where /app/score.py disagrees with the policy, the policy wins. The graded run files are a different set from the ones in /app/runs, so your script has to be right in general, not just on these eight models.

Use only the Python standard library. Do not read the network.

You have 14400 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
