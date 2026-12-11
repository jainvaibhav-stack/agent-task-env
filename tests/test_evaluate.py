import json
import tempfile
import unittest
from pathlib import Path

from agent_task_env import evaluate, trajectory


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.good = trajectory.write(trajectory.build("surge", "edf"), self.dir / "surge-edf.json")

    def test_clean_file_passes_the_floor(self):
        result = evaluate.check(self.good, min_score=70)
        self.assertTrue(result.ok, msg=result.reasons)
        self.assertEqual(70, result.score)

    def test_file_below_the_floor_fails(self):
        result = evaluate.check(self.good, min_score=71)
        self.assertFalse(result.ok)
        self.assertIn("below the floor", result.reasons[0])

    def test_tampered_report_fails(self):
        raw = json.loads(self.good.read_text(encoding="utf-8"))
        raw["report"]["score"] = 95
        tampered = self.dir / "tampered.json"
        tampered.write_text(json.dumps(raw), encoding="utf-8")
        result = evaluate.check(tampered)
        self.assertFalse(result.ok)
        self.assertTrue(any("score" in r for r in result.reasons), msg=result.reasons)

    def test_unreadable_file_fails_instead_of_crashing(self):
        missing = self.dir / "missing.json"
        result = evaluate.check(missing)
        self.assertFalse(result.ok)
        self.assertIn("no such file", result.reasons[0])

    def test_gate_reports_every_file_and_fails_as_a_set(self):
        bad = self.dir / "bad.json"
        bad.write_text("{}", encoding="utf-8")
        results = evaluate.gate([self.good, bad], min_score=0)
        self.assertEqual(2, len(results))
        self.assertFalse(evaluate.passed(results))
        self.assertTrue(results[0].ok)

    def test_result_is_json_serialisable(self):
        result = evaluate.check(self.good)
        json.dumps(result.as_dict())


if __name__ == "__main__":
    unittest.main()
