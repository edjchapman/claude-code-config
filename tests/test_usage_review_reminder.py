"""Behavioural tests for scripts/hooks/usage-review-reminder.sh (issue #184).

Each test runs the hook as the harness does, with a SessionStart payload on
stdin, against a throwaway git repo and a throwaway home directory.
"""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest
from datetime import date, timedelta

from fixtures import git

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
HOOK = REPO_ROOT / "scripts" / "hooks" / "usage-review-reminder.sh"
MARKER = ".claude/usage-review"


class ReminderCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = pathlib.Path(tmp.name)
        self.home = base / "home"
        self.reports = self.home / ".claude" / "usage-review"
        self.repo = base / "repo"
        (self.repo / "src").mkdir(parents=True)
        self.home.mkdir()
        git(self.repo, "init", "-q")
        (self.repo / "src" / "app.txt").write_text("v1\n")
        self.commit("initial")

    def commit(self, message):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", message)

    def opt_in(self):
        (self.repo / ".claude").mkdir(exist_ok=True)
        (self.repo / MARKER).write_text("{}")
        self.commit("opt in")

    def report(self, days_ago):
        self.reports.mkdir(parents=True, exist_ok=True)
        day = date.today() - timedelta(days=days_ago)
        (self.reports / f"{day.isoformat()}.md").write_text("# Usage review\n")
        return day.isoformat()

    def start(self, cwd=None, home=True):
        env = {key: value for key, value in os.environ.items() if key != "HOME"}
        proc = subprocess.run(
            [str(HOOK)],
            input=json.dumps({"hook_event_name": "SessionStart", "cwd": str(cwd or self.repo)}),
            capture_output=True,
            text=True,
            env={**env, "HOME": str(self.home)} if home else env,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        return proc.stdout


class NotOptedInTest(ReminderCase):
    def test_a_repo_without_the_marker_gets_no_output(self):
        self.assertEqual(self.start(), "")

    def test_a_marker_that_is_not_committed_gets_no_output(self):
        (self.repo / ".claude").mkdir()
        (self.repo / MARKER).write_text("{}")
        self.assertEqual(self.start(), "")

        git(self.repo, "add", "-A")
        self.assertEqual(self.start(), "")

    def test_a_directory_that_is_not_a_repo_gets_no_output(self):
        self.assertEqual(self.start(cwd=self.home), "")

    def test_a_stale_report_alone_reminds_nobody(self):
        self.report(days_ago=90)

        self.assertEqual(self.start(), "")

    def test_a_committed_directory_at_the_markers_path_is_not_an_opt_in(self):
        """A dotfiles repo that tracks ~/.claude holds its reports at that path."""
        (self.repo / MARKER).mkdir(parents=True)
        (self.repo / MARKER / "2026-01-01.md").write_text("# Usage review\n")
        self.commit("track the reports")

        self.assertEqual(self.start(), "")

    def test_a_repo_with_no_commit_gets_no_output(self):
        fresh = self.repo.parent / "fresh"
        fresh.mkdir()
        git(fresh, "init", "-q")

        self.assertEqual(self.start(cwd=fresh), "")

    def test_a_directory_that_is_gone_gets_no_output(self):
        self.assertEqual(self.start(cwd=self.repo / "no-such-directory"), "")


class OptedInTest(ReminderCase):
    def setUp(self):
        super().setUp()
        self.opt_in()

    def test_with_no_report_it_prints_one_line(self):
        output = self.start()

        self.assertEqual(len(output.splitlines()), 1)
        self.assertIn("no usage review has been run", output)
        self.assertIn("/ccc-usage-review", output)

    def test_with_a_recent_report_it_is_silent(self):
        for days_ago in (0, 29, 30):
            with self.subTest(days_ago=days_ago):
                shutil.rmtree(self.reports, ignore_errors=True)
                self.report(days_ago)

                self.assertEqual(self.start(), "")

    def test_with_a_report_more_than_thirty_days_old_it_prints_one_line(self):
        day = self.report(days_ago=31)

        output = self.start()

        self.assertEqual(len(output.splitlines()), 1)
        self.assertIn(f"the last usage review was on {day}, more than 30 days ago", output)

    def test_the_newest_report_is_the_one_that_counts(self):
        self.report(days_ago=200)
        self.report(days_ago=45)
        self.assertIn("more than 30 days ago", self.start())

        self.report(days_ago=3)
        self.assertEqual(self.start(), "")

    def test_other_files_in_the_report_directory_are_not_reports(self):
        self.report(days_ago=45)
        for name in (
            "public-report.json",
            "corrections-sample.jsonl",
            "notes.md",
            "9999-99-99.txt",
        ):
            (self.reports / name).write_text("x\n")

        self.assertIn("more than 30 days ago", self.start())

    def test_a_name_that_only_looks_like_a_report_does_not_silence_it(self):
        day = self.report(days_ago=45)
        (self.reports / "9999-99-99.md").write_text("x\n")
        (self.reports / f"{date.today() + timedelta(days=1)}.md").write_text("x\n")
        (self.reports / f"{date.today()}.md").mkdir()

        self.assertIn(f"the last usage review was on {day}", self.start())

    def test_without_a_home_directory_it_is_silent(self):
        self.assertEqual(self.start(home=False), "")

    def test_it_works_from_a_subdirectory_of_the_repo(self):
        self.assertIn("no usage review has been run", self.start(cwd=self.repo / "src"))

    def test_a_payload_it_cannot_read_falls_back_to_the_working_directory(self):
        proc = subprocess.run(
            [str(HOOK)],
            input="not json",
            capture_output=True,
            text=True,
            cwd=self.repo,
            env={**os.environ, "HOME": str(self.home)},
        )

        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("no usage review has been run", proc.stdout)


class BindingTest(unittest.TestCase):
    def test_it_is_wired_to_session_start_and_only_when_a_session_begins(self):
        """Not on resume, clear or compaction: one reminder per session is enough."""
        hooks = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text())["hooks"]

        bound = [
            entry
            for entry in hooks["SessionStart"]
            if any(HOOK.name in hook["command"] for hook in entry["hooks"])
        ]

        self.assertEqual([entry.get("matcher") for entry in bound], ["startup"])


if __name__ == "__main__":
    unittest.main()
