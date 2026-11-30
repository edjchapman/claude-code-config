"""CLI tests for scripts/merge-settings.py and scripts/merge-mcp.py.

The two mergers produce the settings.local.json and .mcp.json of every
project install. Same philosophy as test_generate.py: each test writes a
throwaway templates directory, runs the merger as a subprocess, and asserts
on the JSON it prints, or on the exit code and stderr for a rejected input.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MERGE_SETTINGS = REPO_ROOT / "scripts" / "merge-settings.py"
MERGE_MCP = REPO_ROOT / "scripts" / "merge-mcp.py"


class MergerCase(unittest.TestCase):
    """A templates directory on disk and a runner for one merger script."""

    script: Path

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.templates_dir = Path(tmp.name)

    def write(self, name: str, content: object) -> None:
        path = self.templates_dir / f"{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(content))

    def run_merger(self, *names: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(self.script), str(self.templates_dir), *names],
            capture_output=True,
            text=True,
        )

    def merge(self, *names: str) -> dict:
        result = self.run_merger(*names)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def assert_rejected(self, expected: str, *names: str) -> None:
        result = self.run_merger(*names)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stdout, "")
        self.assertIn(expected, result.stderr)


class MergeSettings(MergerCase):
    script = MERGE_SETTINGS

    def write_permissions(self, name: str, **permissions: object) -> None:
        self.write(name, {"permissions": permissions})

    def test_denied_pattern_is_removed_from_allow_in_every_template(self) -> None:
        self.write_permissions("first", allow=["Bash(git push:*)", "Read"])
        self.write_permissions("second", deny=["Bash(git push:*)"])
        self.write_permissions("third", allow=["Bash(git push:*)", "Glob"])

        permissions = self.merge("first", "second", "third")["permissions"]

        self.assertEqual(permissions["allow"], ["Read", "Glob"])
        self.assertEqual(permissions["deny"], ["Bash(git push:*)"])

    def test_allow_keeps_first_seen_order_without_duplicates(self) -> None:
        self.write_permissions("first", allow=["Write", "Read", "Write"])
        self.write_permissions("second", allow=["Edit", "Read", "Bash(ls:*)"])

        permissions = self.merge("first", "second")["permissions"]

        self.assertEqual(permissions["allow"], ["Write", "Read", "Edit", "Bash(ls:*)"])

    def test_ask_keeps_first_seen_order_without_duplicates(self) -> None:
        self.write_permissions("first", ask=["Write", "Read", "Write"])
        self.write_permissions("second", ask=["Edit", "Read", "Bash(ls:*)"])

        permissions = self.merge("first", "second")["permissions"]

        self.assertEqual(permissions["ask"], ["Write", "Read", "Edit", "Bash(ls:*)"])

    def test_deny_is_sorted_without_duplicates(self) -> None:
        self.write_permissions("first", deny=["Write", "Bash(rm:*)"])
        self.write_permissions("second", deny=["Edit", "Write"])

        permissions = self.merge("first", "second")["permissions"]

        self.assertEqual(permissions["deny"], ["Bash(rm:*)", "Edit", "Write"])

    def test_other_permission_keys_survive_and_the_later_template_wins(self) -> None:
        self.write_permissions(
            "first", allow=["Read"], defaultMode="plan", additionalDirectories=["../shared"]
        )
        self.write_permissions("second", defaultMode="acceptEdits")

        permissions = self.merge("first", "second")["permissions"]

        self.assertEqual(permissions["defaultMode"], "acceptEdits")
        self.assertEqual(permissions["additionalDirectories"], ["../shared"])
        self.assertEqual(permissions["allow"], ["Read"])

    def test_version_is_the_highest_seen(self) -> None:
        self.write("first", {"_version": 2})
        self.write("second", {"_version": 7})
        self.write("third", {"_version": 4})

        self.assertEqual(self.merge("first", "second", "third")["_version"], 7)

    def test_empty_ask_is_dropped(self) -> None:
        self.write_permissions("first", allow=["Read"], ask=[])
        self.write_permissions("second", deny=["Write"])

        permissions = self.merge("first", "second")["permissions"]

        self.assertEqual(permissions, {"allow": ["Read"], "deny": ["Write"]})

    def test_non_object_template_is_rejected(self) -> None:
        self.write("first", ["Read"])

        self.assert_rejected("Template 'first' must be a JSON object", "first")

    def test_non_list_permission_array_is_rejected(self) -> None:
        for key in ("allow", "deny", "ask"):
            with self.subTest(key=key):
                self.write_permissions("first", **{key: "Read"})

                self.assert_rejected(f"'permissions.{key}' in 'first' must be an array", "first")


class MergeMcp(MergerCase):
    script = MERGE_MCP

    def write_servers(self, name: str, **servers: object) -> None:
        self.write(name, {"mcpServers": servers})

    def test_later_template_overrides_a_server_of_the_same_name(self) -> None:
        self.write_servers("first", db={"command": "old"}, docs={"command": "docs"})
        self.write_servers("second", db={"command": "new"})

        servers = self.merge("first", "second")["mcpServers"]

        self.assertEqual(servers, {"db": {"command": "new"}, "docs": {"command": "docs"}})

    def test_fragment_reference_resolves_from_the_fragments_directory(self) -> None:
        self.write("fragments/sqlite", {"command": "uvx", "args": ["mcp-server-sqlite"]})
        self.write_servers("first", db={"$fragment": "sqlite"}, docs={"command": "docs"})

        servers = self.merge("first")["mcpServers"]

        self.assertEqual(servers["db"], {"command": "uvx", "args": ["mcp-server-sqlite"]})
        self.assertEqual(servers["docs"], {"command": "docs"})

    def test_missing_fragment_is_an_error(self) -> None:
        self.write_servers("first", db={"$fragment": "absent"})

        self.assert_rejected(
            f"Fragment not found: {self.templates_dir / 'fragments' / 'absent.json'}", "first"
        )

    def test_non_object_template_is_rejected(self) -> None:
        self.write("first", ["db"])

        self.assert_rejected("Template 'first' must be a JSON object", "first")


if __name__ == "__main__":
    unittest.main()
