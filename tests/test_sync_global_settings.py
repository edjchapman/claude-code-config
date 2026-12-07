"""CLI tests for scripts/sync-global-settings.py (ADR-0002).

Same philosophy as test_generate.py: the CLI is the interface, so every
test builds a fixture source root and target file, invokes the script as a
subprocess, and asserts on exit codes and resulting file bytes — never on
internals.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SYNC = REPO_ROOT / "scripts" / "sync-global-settings.py"

# A minimal source settings.json of managed keys (all in ALLOWED_KEYS).
SOURCE = {
    "tui": "fullscreen",
    "outputStyle": "Explanatory",
    "enabledPlugins": {
        "github@official": True,
        "feature-dev@official": False,
    },
}


def run_sync(source_root: Path, target: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(SYNC),
            "--source-root",
            str(source_root),
            "--target",
            str(target),
            *args,
        ],
        capture_output=True,
        text=True,
    )


class SyncCase(unittest.TestCase):
    """A fixture source root and a home file; holds no tests of its own."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.source_root = self.root / "repo"
        self.source_root.mkdir()
        self.target = self.root / "home" / "settings.json"
        self.target.parent.mkdir()
        self.write_source(SOURCE)

    def write_source(self, config: dict) -> None:
        (self.source_root / "settings.json").write_text(json.dumps(config))

    def write_target(self, config: dict) -> None:
        self.target.write_text(json.dumps(config))

    def read_target(self) -> dict:
        return json.loads(self.target.read_text())


class SyncGlobalSettings(SyncCase):
    def test_managed_keys_mirror_and_personal_keys_survive(self) -> None:
        self.write_target(
            {
                "tui": "inline",  # managed, diverged: repo wins
                "model": "fable",  # personal: untouched
                "permissions": {"allow": ["Bash(ls:*)"]},  # personal: untouched
            }
        )
        result = run_sync(self.source_root, self.target)
        self.assertEqual(result.returncode, 0, result.stderr)
        merged = self.read_target()
        self.assertEqual(merged["tui"], "fullscreen")
        self.assertEqual(merged["model"], "fable")
        self.assertEqual(merged["permissions"], {"allow": ["Bash(ls:*)"]})

    def test_dropped_managed_key_is_deleted(self) -> None:
        # outputStyle is in ALLOWED_KEYS; a repo that stops shipping it
        # cleans it out of the home file.
        self.write_target({"outputStyle": "Explanatory", "model": "fable"})
        self.write_source({"tui": "fullscreen"})
        run_sync(self.source_root, self.target)
        merged = self.read_target()
        self.assertNotIn("outputStyle", merged)
        self.assertEqual(merged["model"], "fable")

    def test_enabled_plugins_merge_per_entry(self) -> None:
        self.write_target(
            {
                "enabledPlugins": {
                    "feature-dev@official": True,  # repo default-off: reverted
                    "figma@personal": True,  # personal: preserved
                }
            }
        )
        run_sync(self.source_root, self.target)
        plugins = self.read_target()["enabledPlugins"]
        self.assertEqual(plugins["feature-dev@official"], False)
        self.assertEqual(plugins["github@official"], True)
        self.assertEqual(plugins["figma@personal"], True)

    def test_symlinked_target_becomes_real_file(self) -> None:
        os.symlink(self.source_root / "settings.json", self.target)
        result = run_sync(self.source_root, self.target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.target.is_symlink())
        self.assertEqual(self.read_target()["tui"], "fullscreen")

    def test_missing_target_is_created_with_managed_keys_only(self) -> None:
        result = run_sync(self.source_root, self.target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_target(), SOURCE)

    def test_idempotent_second_run_reports_in_sync(self) -> None:
        run_sync(self.source_root, self.target)
        second = run_sync(self.source_root, self.target)
        self.assertEqual(second.returncode, 0)
        self.assertIn("already in sync", second.stdout)

    def test_check_warns_on_drift_and_exits_zero(self) -> None:
        self.write_target({"tui": "inline"})
        result = run_sync(self.source_root, self.target, "--check")
        self.assertEqual(result.returncode, 0)
        self.assertIn("drifted", result.stdout)
        # Warn-only: the target must not have been modified.
        self.assertEqual(self.read_target(), {"tui": "inline"})

    def test_check_is_silent_when_in_sync(self) -> None:
        run_sync(self.source_root, self.target)
        result = run_sync(self.source_root, self.target, "--check")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_unparseable_target_is_never_clobbered(self) -> None:
        self.target.write_text("{not json")
        apply_run = run_sync(self.source_root, self.target)
        self.assertEqual(apply_run.returncode, 1)
        self.assertEqual(self.target.read_text(), "{not json")
        check_run = run_sync(self.source_root, self.target, "--check")
        self.assertEqual(check_run.returncode, 0)


def group(command: str) -> dict:
    return {"hooks": [{"type": "command", "command": command}]}


REPO_HOOK = group("repo-hook.sh")
# As iTerm2's installer writes it: the helper's absolute path, quoted.
ITERM2 = group('"/home/someone/.config/iterm2/it2" handle-agent-hook')
FOREIGN = group("someone-elses-hook.sh")


class Iterm2OwnRegistration(SyncCase):
    """iTerm2 re-registers its hook after a sync removes it (issue #270)."""

    def setUp(self) -> None:
        super().setUp()
        self.write_source({**SOURCE, "hooks": {"Stop": [REPO_HOOK]}})

    def hooks_after_sync(self, home_hooks: dict) -> dict:
        self.write_target({**SOURCE, "hooks": home_hooks})
        result = run_sync(self.source_root, self.target)
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.read_target()["hooks"]

    def test_it_is_neither_drift_nor_rewritten(self) -> None:
        # On a wired event, and on one the repo does not wire at all.
        self.write_target(
            {**SOURCE, "hooks": {"Stop": [REPO_HOOK, ITERM2], "Notification": [ITERM2]}}
        )
        before = self.target.read_bytes()

        check = run_sync(self.source_root, self.target, "--check")
        apply = run_sync(self.source_root, self.target)

        self.assertEqual(check.stdout, "")
        self.assertIn("already in sync", apply.stdout)
        self.assertEqual(self.target.read_bytes(), before)

    def test_it_survives_a_sync_that_changes_the_repo_hooks(self) -> None:
        hooks = self.hooks_after_sync({"Stop": [group("retired.sh"), ITERM2]})
        self.assertEqual(hooks, {"Stop": [REPO_HOOK, ITERM2]})

    def test_any_other_foreign_hook_is_still_drift_and_still_removed(self) -> None:
        self.write_target({**SOURCE, "hooks": {"Stop": [REPO_HOOK, FOREIGN, ITERM2]}})
        check = run_sync(self.source_root, self.target, "--check")
        self.assertIn("drifted from the repo (hooks)", check.stdout)

        hooks = self.hooks_after_sync({"Stop": [REPO_HOOK, FOREIGN, ITERM2]})
        self.assertEqual(hooks, {"Stop": [REPO_HOOK, ITERM2]})

    def test_a_group_that_adds_another_command_to_iterm2s_is_not_kept(self) -> None:
        mixed = {"hooks": [*ITERM2["hooks"], *FOREIGN["hooks"]]}
        hooks = self.hooks_after_sync({"Stop": [REPO_HOOK, mixed]})
        self.assertEqual(hooks, {"Stop": [REPO_HOOK]})

    def test_a_lookalike_command_is_not_iterm2s(self) -> None:
        for command in (
            "it2 handle-agent-hook",
            '"/home/someone/.config/iterm2/it2" handle-agent-hook && other.sh',
            "/home/someone/.config/other/it2 handle-agent-hook",
        ):
            with self.subTest(command=command):
                hooks = self.hooks_after_sync({"Stop": [REPO_HOOK, group(command)]})
                self.assertEqual(hooks, {"Stop": [REPO_HOOK]})


if __name__ == "__main__":
    unittest.main()
