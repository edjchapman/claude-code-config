"""Behavioural tests for scripts/hooks/iterm2-status.sh (issue #261).

Each test runs the hook as the harness does, with a payload on stdin, under a
throwaway home directory holding stub helpers. The real iTerm2 helpers are
never run: they would set a status on whichever terminal runs the tests.
"""

import os
import pathlib
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
HOOK = REPO_ROOT / "scripts" / "hooks" / "iterm2-status.sh"
PAYLOAD = '{"hook_event_name":"PreToolUse","tool_name":"Bash"}'

# Records "<helper name> <arguments>|<stdin>" and exits with the status it was built with.
STUB = """#!/usr/bin/env bash
printf '%s %s|%s\\n' "$(basename "$0")" "$*" "$(cat)" >> "{log}"
exit {status}
"""


class Iterm2StatusCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = pathlib.Path(tmp.name)
        self.helpers = self.home / ".config" / "iterm2"
        self.helpers.mkdir(parents=True)
        self.log = self.home / "calls.log"

    def install(self, name, status=0):
        helper = self.helpers / name
        helper.write_text(STUB.format(log=self.log, status=status))
        helper.chmod(0o755)

    def fire(self):
        return subprocess.run(
            [str(HOOK)],
            input=PAYLOAD,
            capture_output=True,
            text=True,
            env={**os.environ, "HOME": str(self.home)},
        )

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_the_newer_helper_is_preferred_and_the_older_one_is_not_run(self):
        """Both report the same status, so running both would report it twice."""
        self.install("it2")
        self.install("cc-status")

        result = self.fire()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [f"it2 handle-agent-hook|{PAYLOAD}"])

    def test_the_older_helper_is_used_when_it_is_the_only_one(self):
        self.install("cc-status")

        result = self.fire()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [f"cc-status |{PAYLOAD}"])

    def test_no_helper_is_the_normal_case_and_does_nothing(self):
        result = self.fire()

        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        self.assertEqual(self.calls(), [])

    def test_a_newer_helper_that_fails_falls_back_to_the_older_one(self):
        """An `it2` too old to know the subcommand exits non-zero; the payload must survive."""
        self.install("it2", status=64)
        self.install("cc-status")

        result = self.fire()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.calls(), [f"it2 handle-agent-hook|{PAYLOAD}", f"cc-status |{PAYLOAD}"]
        )

    def test_a_failing_helper_never_fails_the_hook(self):
        """It is wired on PreToolUse, where a non-zero exit would block the tool call."""
        for helpers in (("it2",), ("cc-status",), ("it2", "cc-status")):
            with self.subTest(helpers=helpers):
                for stale in self.helpers.iterdir():
                    stale.unlink()
                for name in helpers:
                    self.install(name, status=1)

                self.assertEqual(self.fire().returncode, 0)

    def test_a_helper_that_is_not_executable_is_skipped(self):
        self.install("it2")
        (self.helpers / "it2").chmod(0o644)
        self.install("cc-status")

        self.fire()

        self.assertEqual(self.calls(), [f"cc-status |{PAYLOAD}"])


if __name__ == "__main__":
    unittest.main()
