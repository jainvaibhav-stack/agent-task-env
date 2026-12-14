# score-provenance-audit

A published leaderboard came out of a scoring pipeline that carries four silent defects. The agent has to repair the pipeline, then produce an audit that says, for each model, which defect moved its number and which defect changed its rank.

## Difficulty explanation

Nothing about the pipeline looks broken: it runs, it rounds, it ranks, and three of the four defects produce plausible numbers. The work is in noticing that the denominator is wrong when items error, that duplicate item ids resolve the wrong way, that the rounding mode changes a tie at the fourth decimal, and that a coverage rule was never applied. Attributing a cause per model needs the counterfactuals the policy defines, not a general opinion about what is wrong.

## Solution explanation

Implement the policy directly and compare it against the published file. The four defects are independent, so each can be isolated by repairing it alone and re-scoring: that is what the cause vocabulary asks for. The one case that catches people out is the duplicate rule, because the later occurrence carries the score that counts.

## Verification explanation

The verifier runs the submitted `/app/score.py` on a held-out round of run files and compares every score, coverage figure, item count, flag and the ranking exactly. It then compares `/app/audit.json` field by field against the audit the policy implies for the visible round, including the cause codes on each model.

## Relevant experience

Author to complete before submission: one to three sentences, in his own words, on the evaluation work this task is drawn from.
