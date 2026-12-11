import unittest

from agent_task_env import data
from agent_task_env.env import TicketQueueEnv
from agent_task_env.models import Instance, Queue, Ticket


class EnvironmentTest(unittest.TestCase):
    def setUp(self):
        self.env = TicketQueueEnv(data.steady())

    def test_reset_clears_state(self):
        self.env.step("T-006", "billing")
        self.assertEqual(1, len(self.env.assignments))
        obs = self.env.reset()
        self.assertEqual(0, len(self.env.assignments))
        self.assertEqual(0, obs.routed)
        self.assertEqual(len(data.steady().tickets), len(obs.open_tickets))
        self.assertEqual({"billing": 0, "technical": 0, "general": 0}, obs.queue_free_at)

    def test_step_schedules_back_to_back(self):
        self.env.step("T-006", "billing")  # 1 hour
        self.env.step("T-003", "billing")  # 3 hours
        first, second = self.env.assignments
        self.assertEqual((0, 1), (first.start, first.finish))
        self.assertEqual((1, 4), (second.start, second.finish))
        self.assertEqual(4, self.env.queue_free_at("billing"))

    def test_queues_are_independent(self):
        self.env.step("T-006", "billing")
        self.env.step("T-003", "technical")
        self.assertEqual(1, self.env.queue_free_at("billing"))
        self.assertEqual(3, self.env.queue_free_at("technical"))
        self.assertEqual(0, self.env.queue_free_at("general"))

    def test_duplicate_assignment_is_rejected_without_side_effects(self):
        self.env.step("T-006", "billing")
        before = self.env.queue_free_at("billing")
        result = self.env.step("T-006", "general")
        self.assertFalse(result.ok)
        self.assertIn("already assigned", result.reason)
        self.assertEqual(1, len(self.env.assignments))
        self.assertEqual(before, self.env.queue_free_at("billing"))

    def test_unknown_ticket_and_queue_are_rejected(self):
        self.assertFalse(self.env.step("T-999", "billing").ok)
        self.assertFalse(self.env.step("T-006", "nope").ok)
        self.assertEqual(0, len(self.env.assignments))

    def test_capacity_is_enforced(self):
        env = TicketQueueEnv(
            Instance(
                name="tiny",
                queues=(Queue("only", 2),),
                tickets=(Ticket("A", 1, 2, 5), Ticket("B", 1, 1, 5)),
            )
        )
        self.assertTrue(env.step("A", "only").ok)
        result = env.step("B", "only")
        self.assertFalse(result.ok)
        self.assertIn("capacity", result.reason)
        self.assertEqual([], env.feasible_queues(env.ticket("B")))

    def test_clone_is_independent_of_its_parent(self):
        clone = self.env.clone()
        self.assertTrue(clone.step("T-006", "billing").ok)
        self.assertEqual(1, len(clone.assignments))
        self.assertEqual(0, len(self.env.assignments))
        self.assertEqual(1, clone.queue_free_at("billing"))
        self.assertEqual(0, self.env.queue_free_at("billing"))

    def test_done_only_when_every_ticket_is_routed(self):
        self.assertFalse(self.env.done)
        self.assertEqual(0, self.env.observation().routed)
        self.env.step("T-006", "billing")
        self.assertFalse(self.env.done)
        self.assertEqual(1, self.env.observation().routed)

        # Greedy fill: first queue with room wins. Every ticket fits on steady.
        for ticket in data.steady().tickets:
            queues = self.env.feasible_queues(ticket)
            self.assertTrue(queues, msg=f"no room for {ticket.id}")
            self.env.step(ticket.id, queues[0])
        self.assertTrue(self.env.done)
        self.assertEqual(len(data.steady().tickets), len(self.env.assignments))


if __name__ == "__main__":
    unittest.main()
