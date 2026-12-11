"""The checked-in demo page must match what the code would render right now.

A generated artefact that drifts from its generator is worse than no artefact:
it shows numbers the code no longer produces. This test is the drift alarm.
"""

import unittest
from pathlib import Path

from agent_task_env import data, render

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "demo" / "index.html"
REGENERATE = "python -m agent_task_env demo --out demo/index.html"


class DemoPageTest(unittest.TestCase):
    def test_page_exists(self):
        self.assertTrue(PAGE.exists(), msg=f"demo/index.html is missing; run: {REGENERATE}")

    def test_page_matches_a_fresh_render(self):
        expected = render.page([data.steady(), data.surge(), data.hard()])
        actual = PAGE.read_text(encoding="utf-8")
        self.assertEqual(expected, actual, msg=f"demo/index.html is stale; run: {REGENERATE}")

    def test_page_is_not_trivially_small(self):
        self.assertGreater(PAGE.stat().st_size, 5000)


if __name__ == "__main__":
    unittest.main()
