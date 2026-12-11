import unittest

from agent_task_env import benchmark


class SweepTest(unittest.TestCase):
    def test_sweep_is_reproducible(self):
        first = benchmark.sweep(benchmark.seed_range(5, start=3))
        second = benchmark.sweep(benchmark.seed_range(5, start=3))
        self.assertEqual([s.as_dict() for s in first], [s.as_dict() for s in second])

    def test_best_mean_comes_first(self):
        summaries = benchmark.sweep(benchmark.seed_range(5))
        means = [s.mean for s in summaries]
        self.assertEqual(sorted(means, reverse=True), means)

    def test_every_seed_is_won_by_someone(self):
        summaries = benchmark.sweep(benchmark.seed_range(6))
        # wins counts every policy that was (joint) best on a seed, so the total
        # is at least one per seed and can be higher when policies tie.
        self.assertGreaterEqual(sum(s.wins for s in summaries), 6)
        for summary in summaries:
            self.assertLessEqual(summary.wins, 6)

    def test_planner_has_the_best_mean(self):
        summaries = benchmark.sweep(benchmark.seed_range(5))
        self.assertEqual("beam", summaries[0].policy)

    def test_earliest_deadline_first_beats_worst_first_across_seeds(self):
        by_policy = {s.policy: s for s in benchmark.sweep(benchmark.seed_range(10))}
        self.assertGreater(by_policy["edf"].mean, by_policy["latest-deadline-first"].mean)
        self.assertGreaterEqual(by_policy["edf"].mean, by_policy["severity"].mean)

    def test_scores_by_seed_covers_every_combination(self):
        rows = benchmark.scores_by_seed(benchmark.seed_range(4), ["edf", "severity"])
        self.assertEqual(4, len(rows))
        for row in rows.values():
            self.assertEqual({"edf", "severity"}, set(row))

    def test_unknown_policy_and_empty_seeds_are_refused(self):
        with self.assertRaises(ValueError):
            benchmark.scores_by_seed([1], ["nope"])
        with self.assertRaises(ValueError):
            benchmark.seed_range(0)
        with self.assertRaises(ValueError):
            benchmark.sweep([])


if __name__ == "__main__":
    unittest.main()
