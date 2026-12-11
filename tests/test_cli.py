import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from agent_task_env import cli


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def _quiet(self, argv):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = cli.main(argv)
        return code, buffer.getvalue()

    def test_bare_run_still_works_without_a_subcommand(self):
        code, output = self._quiet(["--instance", "steady", "--policy", "edf"])
        self.assertEqual(0, code)
        self.assertIn("score 100", output)

    def test_record_then_eval_round_trip(self):
        out = self.dir / "steady-edf.json"
        code, output = self._quiet(["record", "--instance", "steady", "--policy", "edf",
                                    "--out", str(out)])
        self.assertEqual(0, code)
        self.assertTrue(out.exists(), msg=output)

        code, output = self._quiet(["eval", str(out), "--min-score", "100"])
        self.assertEqual(0, code)
        self.assertIn("PASS", output)

    def test_eval_exits_non_zero_when_the_floor_is_missed(self):
        out = self.dir / "surge-edf.json"
        self._quiet(["record", "--instance", "surge", "--policy", "edf", "--out", str(out)])
        code, output = self._quiet(["eval", str(out), "--min-score", "90"])
        self.assertEqual(1, code)
        self.assertIn("FAIL", output)

    def test_demo_writes_a_page(self):
        out = self.dir / "demo.html"
        code, output = self._quiet(["demo", "--out", str(out), "--instances", "steady",
                                    "--policy", "edf"])
        self.assertEqual(0, code, msg=output)
        self.assertTrue(out.exists())
        self.assertTrue(out.read_text(encoding="utf-8").startswith("<!doctype html>"))

    def test_json_output_is_parseable(self):
        import json

        code, output = self._quiet(["run", "--instance", "surge", "--policy", "all", "--json"])
        self.assertEqual(0, code)
        parsed = json.loads(output)
        self.assertEqual(4, len(parsed))  # three scripted policies plus the planner
        self.assertEqual({"instance", "policy", "routed", "of_tickets", "score", "sla_breaches",
                          "lateness_hours", "unrouted", "inversions", "makespan", "queue_load",
                          "penalty", "notes"}, set(parsed[0]))


if __name__ == "__main__":
    unittest.main()
