import json
import tempfile
import unittest
from pathlib import Path

from agent_task_env import data, policies, trajectory
from agent_task_env.env import TicketQueueEnv


def _steady_edf():
    return policies.run(data.steady(), policies.edf)


class TrajectoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_round_trip_preserves_actions_and_report(self):
        record = trajectory.build("steady", "edf")
        path = trajectory.write(record, self.dir / "steady.json")
        loaded = trajectory.read(path)
        self.assertEqual(record.actions, loaded.actions)
        self.assertEqual(record.report, loaded.report)
        self.assertEqual("steady", loaded.instance)
        self.assertEqual("edf", loaded.policy)

    def test_recorded_actions_match_the_run(self):
        env = _steady_edf()
        record = trajectory.record("steady", "edf", env)
        self.assertEqual([(a.ticket_id, a.queue_id) for a in env.assignments], list(record.actions))
        self.assertEqual(100, record.report["score"])

    def test_replay_reproduces_the_schedule(self):
        env = _steady_edf()
        record = trajectory.record("steady", "edf", env)
        replayed = trajectory.replay(record)
        self.assertEqual(
            [(a.ticket_id, a.queue_id, a.start, a.finish) for a in env.assignments],
            [(a.ticket_id, a.queue_id, a.start, a.finish) for a in replayed.assignments],
        )

    def test_clean_trajectory_verifies_without_problems(self):
        self.assertEqual([], trajectory.verify(trajectory.build("steady", "edf")))

    def test_tampered_score_is_caught(self):
        record = trajectory.build("steady", "edf")
        data_dict = record.to_dict()
        data_dict["report"]["score"] = 99
        tampered = trajectory.Trajectory.from_dict(data_dict)
        problems = trajectory.verify(tampered)
        self.assertTrue(any("score" in p for p in problems), msg=problems)

    def test_missing_action_shows_up_as_a_different_result(self):
        record = trajectory.build("steady", "edf")
        data_dict = record.to_dict()
        data_dict["actions"] = data_dict["actions"][:-1]
        problems = trajectory.verify(trajectory.Trajectory.from_dict(data_dict))
        self.assertTrue(any("unrouted" in p or "score" in p for p in problems), msg=problems)

    def test_duplicate_action_cannot_be_replayed(self):
        record = trajectory.build("steady", "edf")
        data_dict = record.to_dict()
        data_dict["actions"] = [data_dict["actions"][0], data_dict["actions"][0]]
        with self.assertRaises(trajectory.TrajectoryError) as caught:
            trajectory.replay(trajectory.Trajectory.from_dict(data_dict))
        self.assertIn("rejected", str(caught.exception))

    def test_unknown_instance_is_refused(self):
        with self.assertRaises(trajectory.TrajectoryError):
            trajectory.Trajectory.from_dict(
                {"format": trajectory.FORMAT, "instance": "mars", "policy": "x",
                 "actions": [], "report": {}}
            )

    def test_wrong_format_is_refused(self):
        with self.assertRaises(trajectory.TrajectoryError):
            trajectory.Trajectory.from_dict({"format": "v0", "instance": "steady",
                                             "actions": [], "report": {}})

    def test_missing_file_and_bad_json_are_refused(self):
        with self.assertRaises(trajectory.TrajectoryError):
            trajectory.read(self.dir / "nope.json")
        bad = self.dir / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        with self.assertRaises(trajectory.TrajectoryError):
            trajectory.read(bad)

    def test_written_file_is_readable_json_with_the_format_stamp(self):
        path = trajectory.write(trajectory.build("surge", "edf"), self.dir / "surge.json")
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(trajectory.FORMAT, raw["format"])
        self.assertEqual("surge", raw["instance"])
        self.assertIsInstance(raw["actions"], list)


if __name__ == "__main__":
    unittest.main()
