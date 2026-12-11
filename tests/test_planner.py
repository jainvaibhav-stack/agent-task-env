import unittest

from agent_task_env import data, generator, planner, policies, registry
from agent_task_env.env import TicketQueueEnv
from agent_task_env.scoring import score


class PlannerTest(unittest.TestCase):
    def _scores(self, instance):
        edf = score(instance, policies.run(instance, policies.edf).assignments).score
        beam = score(instance, planner.plan(instance).assignments).score
        return edf, beam

    def test_plan_is_deterministic(self):
        instance = data.hard()
        first = [(a.ticket_id, a.queue_id) for a in planner.plan(instance).assignments]
        second = [(a.ticket_id, a.queue_id) for a in planner.plan(instance).assignments]
        self.assertEqual(first, second)

    def test_plan_only_emits_feasible_schedules(self):
        instance = data.hard()
        env = planner.plan(instance)
        capacities = {q.id: q.capacity for q in instance.queues}
        by_queue = {}
        for assignment in env.assignments:
            self.assertLessEqual(assignment.finish, capacities[assignment.queue_id])
            by_queue.setdefault(assignment.queue_id, []).append(assignment)
        for rows in by_queue.values():
            rows.sort(key=lambda a: a.start)
            for previous, following in zip(rows, rows[1:]):
                self.assertLessEqual(previous.finish, following.start)

    def test_search_actions_replay_cleanly(self):
        instance = data.surge()
        actions = planner.search(instance, width=2)
        env = TicketQueueEnv(instance)
        for ticket_id, queue_id in actions:
            self.assertTrue(env.step(ticket_id, queue_id).ok)

    def test_beam_beats_edf_on_the_generated_instance(self):
        edf, beam = self._scores(data.hard())
        self.assertGreater(beam, edf)

    def test_beam_is_never_worse_than_edf_across_seeds(self):
        for seed in range(1, 11):
            instance = generator.generate(seed)
            edf, beam = self._scores(instance)
            self.assertGreaterEqual(beam, edf, msg=f"seed {seed}: beam {beam} vs edf {edf}")

    def test_beam_mean_beats_edf_mean_across_seeds(self):
        edf_total = beam_total = 0
        seeds = range(1, 11)
        for seed in seeds:
            instance = generator.generate(seed)
            edf, beam = self._scores(instance)
            edf_total += edf
            beam_total += beam
        self.assertGreater(beam_total, edf_total)

    def test_width_must_be_positive(self):
        with self.assertRaises(ValueError):
            planner.search(data.steady(), width=0)

    def test_beam_policy_is_registered_and_runs(self):
        self.assertIn("beam", registry.ALL)
        env = policies.run(data.steady(), registry.get("beam"))
        self.assertEqual(len(data.steady().tickets), len(env.assignments))


if __name__ == "__main__":
    unittest.main()
