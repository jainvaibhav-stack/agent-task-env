import unittest

from agent_task_env import data, policies, render, registry
from agent_task_env.scoring import score


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.page = render.page([data.steady(), data.surge()], ["edf", "latest-deadline-first"])

    def test_output_is_a_complete_document(self):
        self.assertTrue(self.page.startswith("<!doctype html>"))
        self.assertIn("</html>", self.page)

    def test_render_is_deterministic(self):
        again = render.page([data.steady(), data.surge()], ["edf", "latest-deadline-first"])
        self.assertEqual(self.page, again)

    def test_real_scores_appear_in_the_page(self):
        for instance in (data.steady(), data.surge()):
            for name in ("edf", "latest-deadline-first"):
                expected = score(instance, policies.run(instance, registry.get(name)).assignments).score
                self.assertIn(f'<span class="score">{expected}</span>', self.page, msg=f"{instance.name}/{name}")

    def test_real_assignments_appear_as_blocks(self):
        env = policies.run(data.steady(), registry.get("edf"))
        for assignment in env.assignments:
            self.assertIn(f">{assignment.ticket_id}</div>", self.page)

    def test_page_needs_nothing_from_the_network(self):
        for needle in ('<script src', '<link ', '<img', '@import', 'fonts.googleapis'):
            self.assertNotIn(needle, self.page)
        # The only external reference allowed is the repository link in the footer.
        external = self.page.count("https://")
        self.assertEqual(1, external)

    def test_horizon_comes_from_the_instance_not_a_constant(self):
        page = render.page([data.hard()], ["edf"])
        horizon = max(q.capacity for q in data.hard().queues)
        self.assertIn(f'data-horizon="{horizon}"', page)
        self.assertIn(f"hour {horizon}</span>", page)

    def test_single_policy_render_has_no_best_badge(self):
        page = render.page([data.steady()], ["edf"])
        self.assertNotIn("pname best", page)

    def test_dropped_tickets_are_named(self):
        page = render.page([data.surge()], ["latest-deadline-first"])
        env = policies.run(data.surge(), registry.get("latest-deadline-first"))
        routed = {a.ticket_id for a in env.assignments}
        dropped = [t.id for t in data.surge().tickets if t.id not in routed]
        if dropped:
            self.assertIn("Left unrouted:", page)
            self.assertIn(dropped[0], page)


if __name__ == "__main__":
    unittest.main()
