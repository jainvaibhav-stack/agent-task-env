# Leaderboard scoring policy v1.4

## Run files

One JSONL file per model, one object per line: item_id, status, score. status is "ok" or "error". score is a number between 0 and 1 when status is "ok", and null when status is "error".

## Scoring a model

1. Dedupe. If an item_id appears more than once in a run, keep the LAST occurrence in file order and discard the earlier ones.
2. n_items is the number of distinct item_ids after dedupe.
3. An item kept with status "error" contributes 0 to the total and still counts in n_items. It is not dropped and it is not excluded from the denominator.
4. score = (sum of the scores of the "ok" items) / n_items.
5. coverage = (number of "ok" items) / n_items.
6. Round score and coverage to 4 decimal places using ROUND_HALF_UP. Never use banker's rounding.
7. A model whose coverage is below 0.90 is flagged insufficient_coverage.

## Ranking

Models that are not flagged come first, ordered by score descending and then by name ascending. Flagged models come after all unflagged models, ordered by name ascending. A flagged model never outranks an unflagged one, whatever its score.

## The four defects in the published pipeline

The published numbers came from a pipeline with four defects. Each has a code:

- DEDUPE_KEPT_FIRST: kept the first occurrence of a duplicated item_id instead of the last.
- DROPPED_ERRORS: dropped error items from the denominator as well as the numerator.
- ROUNDING_MODE: rounded with banker's rounding instead of ROUND_HALF_UP.
- COVERAGE_IGNORED: ranked by score alone, without the insufficient_coverage rule.

## Attributing a cause

For DEDUPE_KEPT_FIRST, DROPPED_ERRORS and ROUNDING_MODE: the code belongs on a model when repairing that single defect alone, leaving the other three in place, changes that model's rounded score. Otherwise it does not belong on that model.

For COVERAGE_IGNORED: the code belongs on every model the policy flags as insufficient_coverage, because the published ranking ordered it on score alone. It does not belong on a model the policy does not flag.

Every published number in this round is either right or explained by at least one code.

## Output schema of the scoring pipeline

The pipeline writes one JSON object:

{
  "models": [{"name": ..., "score": ..., "coverage": ..., "n_items": ..., "ok_items": ..., "insufficient_coverage": true|false}, ...],
  "ranking": [names in rank order]
}

models is sorted by name ascending. score and coverage are rounded as above. n_items and ok_items are integers.
