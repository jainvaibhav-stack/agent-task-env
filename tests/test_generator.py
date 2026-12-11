import unittest

from agent_task_env import data, generator
from agent_task_env.models import Instance


class GeneratorTest(unittest.TestCase):
    def test_same_seed_gives_the_same_instance(self):
        first = generator.generate(11)
        second = generator.generate(11)
        self.assertEqual(first, second)

    def test_different_seeds_give_different_instances(self):
        self.assertNotEqual(generator.generate(1), generator.generate(2))

    def test_parameters_are_respected(self):
        instance = generator.generate(5, tickets=12, queues=4, horizon=6, load=1.2)
        self.assertEqual(12, len(instance.tickets))
        self.assertEqual(4, len(instance.queues))
        self.assertEqual({6}, {q.capacity for q in instance.queues})
        self.assertEqual(round(1.2 * 4 * 6), instance.total_effort)
        for ticket in instance.tickets:
            self.assertIn(ticket.effort, (1, 2, 3))
            self.assertGreaterEqual(ticket.deadline, 2)
            self.assertIn(ticket.severity, (1, 2, 3))

    def test_ids_are_unique_and_stable(self):
        instance = generator.generate(3, tickets=12)
        ids = [t.id for t in instance.tickets]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids, [t.id for t in generator.generate(3, tickets=12).tickets])

    def test_impossible_parameters_are_refused(self):
        with self.assertRaises(ValueError):
            generator.generate(1, tickets=2, queues=1, horizon=10, load=3.0)  # 30h over 2 tickets
        with self.assertRaises(ValueError):
            generator.generate(1, tickets=0)
        with self.assertRaises(ValueError):
            generator.generate(1, load=0)

    def test_hardness_reports_the_load(self):
        instance = generator.generate(9, tickets=16, queues=3, horizon=8, load=1.35)
        stats = generator.hardness(instance)
        self.assertEqual(16, stats["tickets"])
        self.assertAlmostEqual(instance.total_effort / instance.total_capacity, stats["load"], places=3)
        self.assertGreater(stats["load"], 1.0)
        self.assertGreaterEqual(stats["tight_deadline_share"], 0.0)
        self.assertLessEqual(stats["tight_deadline_share"], 1.0)

    def test_hard_instance_is_generated_from_a_fixed_seed(self):
        instance = data.hard()
        self.assertIsInstance(instance, Instance)
        self.assertEqual("hard", instance.name)
        self.assertEqual(data.hard(), instance)
        self.assertIn("hard", data.INSTANCES)


if __name__ == "__main__":
    unittest.main()
