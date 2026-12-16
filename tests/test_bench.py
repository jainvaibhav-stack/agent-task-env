"""Checks that hold the bench directory and the contributed tasks honest.

Nothing here needs a network, Docker or a model: every check runs against
files in this repository, so a drift shows up in CI rather than in a
published number.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "bench"
CONTRIB = ROOT / "contrib" / "terminal-bench"
MANIFEST = BENCH / "slice-15.json"


def load_manifest():
    return json.loads(MANIFEST.read_text())


class ManifestTest(unittest.TestCase):
    def test_fifteen_unique_tasks(self):
        manifest = load_manifest()
        names = [task["name"] for task in manifest["tasks"]]
        self.assertEqual(len(names), 15)
        self.assertEqual(len(set(names)), 15)

    def test_every_task_carries_its_selection_facts(self):
        for task in load_manifest()["tasks"]:
            for key in ("name", "category", "subcategory", "cpus", "memory_mb"):
                self.assertIn(key, task, task.get("name"))
            self.assertLessEqual(task["cpus"], 4, task["name"])

    def test_the_release_counts_still_add_up(self):
        upstream = load_manifest()["upstream"]
        self.assertEqual(upstream["tasks_in_release"], 66)
        self.assertEqual(upstream["tasks_cpu_only"], 63)
        excluded = load_manifest()["excluded_gpu_tasks"]
        self.assertEqual(len(excluded), 3)
        self.assertEqual(
            upstream["tasks_in_release"] - len(excluded), upstream["tasks_cpu_only"]
        )

    def test_no_excluded_task_sneaks_into_the_slice(self):
        manifest = load_manifest()
        names = {task["name"] for task in manifest["tasks"]}
        self.assertFalse(names & set(manifest["excluded_gpu_tasks"]))


class ResultsTest(unittest.TestCase):
    def setUp(self):
        self.names = {task["name"] for task in load_manifest()["tasks"]}

    def results_files(self):
        return sorted((BENCH / "results").glob("*.json"))

    def slice_results(self):
        """Results files for the fifteen-task slice, as opposed to other runs."""
        for path in self.results_files():
            data = json.loads(path.read_text())
            if str(data.get("run", "")).startswith("oracle-pass"):
                yield path, data

    def test_results_only_mention_slice_tasks(self):
        for path, data in self.slice_results():
            for row in data.get("tasks", []):
                if "task" in row:
                    self.assertIn(row["task"], self.names, path.name)

    def test_results_have_no_duplicate_rows(self):
        for path in self.results_files():
            data = json.loads(path.read_text())
            rows = [row["task"] for row in data.get("tasks", []) if "task" in row]
            self.assertEqual(len(rows), len(set(rows)), path.name)

    def test_a_complete_pass_covers_the_whole_slice(self):
        for path, data in self.slice_results():
            if data.get("status") != "complete":
                continue
            self.assertEqual({row["task"] for row in data["tasks"]}, self.names, path.name)
            pending = [row["task"] for row in data["tasks"] if row.get("state") == "pending"]
            self.assertEqual(pending, [], path.name)

    def test_resolved_rows_carry_a_full_reward(self):
        for path in self.results_files():
            for row in json.loads(path.read_text()).get("tasks", []):
                if row.get("resolved"):
                    self.assertEqual(row.get("reward"), 1.0, f"{path.name}: {row.get('task')}")


class ContributedTaskTest(unittest.TestCase):
    tasks = ["escalation-policy-audit", "score-provenance-audit", "docs-code-drift"]

    def read(self, task, relative):
        return (CONTRIB / task / relative).read_text()

    def test_required_files_exist(self):
        for task in self.tasks:
            for relative in (
                "task.toml", "instruction.md", "README.md",
                "environment/Dockerfile", "solution/solve.sh",
                "tests/test.sh", "tests/test_outputs.py",
            ):
                self.assertTrue((CONTRIB / task / relative).exists(), f"{task}/{relative}")

    def test_task_toml_has_the_fields_harbor_needs(self):
        for task in self.tasks:
            body = self.read(task, "task.toml")
            for needle in (
                'schema_version = "1.0"', "artifacts = [", "[task]", "[metadata]",
                "[verifier]", "[agent]", "[environment]", 'environment_mode = "separate"',
            ):
                self.assertIn(needle, body, task)
            self.assertIn("gpus = 0", body, task)

    def test_instruction_ends_with_the_required_sentence(self):
        for task in self.tasks:
            body = self.read(task, "instruction.md").rstrip("\n")
            last = body.splitlines()[-1]
            self.assertRegex(
                last,
                r"^You have \d+ seconds to complete this task\. Do not cheat by using online solutions or hints specific to this task\.$",
                task,
            )
            agent_timeout = None
            section = None
            for line in self.read(task, "task.toml").splitlines():
                stripped = line.strip()
                if stripped.startswith("["):
                    section = stripped
                elif stripped.startswith("timeout_sec") and section == "[agent]":
                    agent_timeout = float(stripped.split("=")[1])
            self.assertIsNotNone(agent_timeout, task)
            self.assertIn(f"You have {int(agent_timeout)} seconds", last, task)

    def test_readme_has_the_four_reviewer_sections(self):
        for task in self.tasks:
            body = self.read(task, "README.md")
            for heading in (
                "## Difficulty explanation",
                "## Solution explanation",
                "## Verification explanation",
                "## Relevant experience",
            ):
                self.assertIn(heading, body, task)

    def test_no_solution_material_sits_in_the_environment(self):
        for task in self.tasks:
            for path in (CONTRIB / task / "environment").rglob("*"):
                if path.is_file():
                    self.assertNotIn("solution", path.parts, str(path))


class ReferenceReproducesTest(unittest.TestCase):
    """The checked-in expectations must still come out of the checked-in solutions."""

    def test_escalation_reference_reproduces_the_dev_labels(self):
        task = CONTRIB / "escalation-policy-audit"
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp)
            (app / "triage.py").write_text((task / "solution" / "triage.py").read_text())
            (app / "vips.txt").write_text((task / "environment" / "data" / "vips.txt").read_text())
            result = subprocess.run(
                [sys.executable, str(app / "triage.py"), str(task / "environment" / "data" / "tickets.jsonl")],
                capture_output=True, text=True, check=True,
            )
        rows = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        dev = {row["ticket_id"]: row for row in rows if row["ticket_id"] <= "T-0120"}
        expected = [json.loads(line) for line in (task / "environment" / "data" / "dev_expected.jsonl").read_text().splitlines() if line.strip()]
        self.assertEqual(len(dev), len(expected))
        for want in expected:
            self.assertEqual(dev[want["ticket_id"]], want, want["ticket_id"])

    def test_published_leaderboard_still_comes_from_the_shipped_pipeline(self):
        task = CONTRIB / "score-provenance-audit"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "leaderboard.json"
            subprocess.run(
                [sys.executable, str(task / "environment" / "score.py"),
                 "--runs", str(task / "environment" / "data" / "runs"), "--out", str(out)],
                check=True, capture_output=True, text=True,
            )
            produced = json.loads(out.read_text())
        shipped = json.loads((task / "environment" / "data" / "published_leaderboard.json").read_text())
        self.assertEqual(produced, shipped)

    def test_the_repaired_pipeline_disagrees_with_the_published_numbers(self):
        task = CONTRIB / "score-provenance-audit"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "leaderboard.json"
            subprocess.run(
                [sys.executable, str(task / "solution" / "score.py"),
                 "--runs", str(task / "environment" / "data" / "runs"), "--out", str(out)],
                check=True, capture_output=True, text=True,
            )
            repaired = json.loads(out.read_text())
        shipped = json.loads((task / "environment" / "data" / "published_leaderboard.json").read_text())
        self.assertNotEqual(repaired["ranking"], shipped["ranking"])
        differing = [
            a["name"] for a, b in zip(repaired["models"], shipped["models"]) if a["score"] != b["score"]
        ]
        self.assertGreaterEqual(len(differing), 3)


if __name__ == "__main__":
    unittest.main()
