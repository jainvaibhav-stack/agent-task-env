import unittest

from agent_task_env import data, policies
from agent_task_env.scoring import score


class PolicyTest(unittest.TestCase):
    def test_edf_finishes_the_steady_day(self):
        instance = data.steady()
        env = policies.run(instance, policies.edf)
        self.assertEqual(len(instance.tickets), len(env.assignments))
        self.assertEqual(100, score(instance, env.assignments).score)

    def test_edf_beats_worst_first_on_both_instances(self):
        for factory in (data.steady, data.surge):
            instance = factory()
            good = score(instance, policies.run(instance, policies.edf).assignments)
            bad = score(instance, policies.run(instance, policies.latest_deadline_first).assignments)
            self.assertGreater(good.score, bad.score, msg=instance.name)

    def test_surge_forces_some_tickets_to_be_left_out(self):
        instance = data.surge()
        env = policies.run(instance, policies.edf)
        self.assertLess(len(env.assignments), len(instance.tickets))
        self.assertEqual(13, len(env.assignments))  # 24h of capacity, 29h of work

    def test_every_policy_only_emits_feasible_schedules(self):
        for factory in (data.steady, data.surge):
            instance = factory()
            capacities = {q.id: q.capacity for q in instance.queues}
            for name, policy in policies.POLICIES.items():
                env = policies.run(instance, policy)
                by_queue = {}
                for a in env.assignments:
                    self.assertLessEqual(a.finish, capacities[a.queue_id], msg=f"{instance.name}/{name}")
                    by_queue.setdefault(a.queue_id, []).append(a)
                for rows in by_queue.values():
                    rows.sort(key=lambda a: a.start)
                    for previous, following in zip(rows, rows[1:]):
                        self.assertLessEqual(previous.finish, following.start, msg=f"{instance.name}/{name}")


if __name__ == "__main__":
    unittest.main()
