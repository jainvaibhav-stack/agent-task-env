import unittest

from agent_task_env import data, policies
from agent_task_env.env import Assignment, TicketQueueEnv
from agent_task_env.models import Instance, Queue, Ticket
from agent_task_env.scoring import (
    PENALTY_PER_INVERSION,
    PENALTY_PER_UNROUTED,
    count_inversions,
    score,
)


class ScoringTest(unittest.TestCase):
    def test_clean_run_scores_full_marks(self):
        env = policies.run(data.steady(), policies.edf)
        report = score(env.instance, env.assignments)
        self.assertEqual(100, report.score)
        self.assertEqual(0, report.unrouted)
        self.assertEqual(0, report.inversions)
        self.assertEqual(0, report.lateness_hours)
        self.assertEqual(0, report.sla_breaches)

    def test_bad_ordering_scores_below_good_ordering(self):
        instance = data.steady()
        good = score(instance, policies.run(instance, policies.edf).assignments)
        bad = score(instance, policies.run(instance, policies.latest_deadline_first).assignments)
        self.assertLess(bad.score, good.score)
        self.assertGreater(bad.lateness_hours, good.lateness_hours)
        self.assertGreater(bad.inversions, good.inversions)

    def test_score_never_goes_below_zero(self):
        # Twelve tickets, all due at hour 1, three hours of work each, in three
        # queues that can each hold four. Every one of them is hours late.
        hopeless = Instance(
            name="hopeless",
            queues=tuple(Queue(f"q{i}", 12) for i in range(3)),
            tickets=tuple(Ticket(f"T{i:02d}", 1, 3, 1) for i in range(12)),
        )
        env = TicketQueueEnv(hopeless)
        for index, ticket in enumerate(hopeless.tickets):
            env.step(ticket.id, f"q{index % 3}")
        report = score(hopeless, env.assignments)
        self.assertEqual(0, report.score)
        self.assertGreater(report.lateness_hours, 0)

    def test_one_missing_ticket_costs_exactly_one_unrouted_penalty(self):
        instance = data.steady()
        assignments = list(policies.run(instance, policies.edf).assignments)
        dropped = assignments.pop()  # the last ticket routed
        report = score(instance, assignments)
        self.assertEqual(1, report.unrouted)
        self.assertEqual(0, report.lateness_hours)
        self.assertEqual(100 - PENALTY_PER_UNROUTED, report.score)
        self.assertIn(dropped.ticket_id, " ".join(report.notes))

    def test_inversion_is_counted_once_per_pair(self):
        instance = Instance(
            name="pair",
            queues=(Queue("only", 10),),
            tickets=(Ticket("tight", 1, 1, 2), Ticket("loose", 3, 1, 9)),
        )
        loose_first = [
            Assignment("loose", "only", 0, 1, 9, 3),
            Assignment("tight", "only", 1, 2, 2, 1),
        ]
        self.assertEqual(1, count_inversions(instance, loose_first))
        report = score(instance, loose_first)
        self.assertEqual(PENALTY_PER_INVERSION, 100 - report.score)

    def test_correct_order_has_no_inversions(self):
        instance = Instance(
            name="pair",
            queues=(Queue("only", 10),),
            tickets=(Ticket("tight", 1, 1, 2), Ticket("loose", 3, 1, 9)),
        )
        tight_first = [
            Assignment("tight", "only", 0, 1, 2, 1),
            Assignment("loose", "only", 1, 2, 9, 3),
        ]
        self.assertEqual(0, count_inversions(instance, tight_first))
        self.assertEqual(100, score(instance, tight_first).score)

    def test_scoring_ignores_how_the_run_was_produced(self):
        instance = data.steady()
        env = policies.run(instance, policies.edf)
        copied = [Assignment(**a.as_dict()) for a in env.assignments]
        self.assertEqual(score(instance, env.assignments).score, score(instance, copied).score)


if __name__ == "__main__":
    unittest.main()
