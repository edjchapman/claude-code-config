"""Behavioural tests for scripts/hooks/format-on-edit.sh.

Each test runs the hook as the harness does, with a payload on stdin, against a
throwaway git repo and a stub `ruff` on PATH that records how it was called. The
real ruff is never run: the tests are about which repos get `ruff format`, not
about what ruff does to a file.
"""

import json
import os
import pathlib
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
HOOK = REPO_ROOT / "scripts" / "hooks" / "format-on-edit.sh"

# Records "ruff <arguments>" and succeeds.
STUB = """#!/usr/bin/env bash
printf 'ruff %s\\n' "$*" >> "{log}"
"""


class FormatOnEditCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.log = self.tmp / "calls.log"
        stub = self.bin / "ruff"
        stub.write_text(STUB.format(log=self.log))
        stub.chmod(0o755)

    def repo(self, name, files=None):
        """A git repo holding `files` (relative path to content) and one module."""
        root = self.tmp / name
        root.mkdir()
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        for rel, text in (files or {}).items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        return root

    def module(self, directory):
        path = pathlib.Path(directory) / "mod.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n")
        return path

    def fire(self, path, cwd=None):
        payload = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(path)}})
        result = subprocess.run(
            [str(HOOK)],
            input=payload,
            capture_output=True,
            text=True,
            cwd=cwd or self.tmp,
            env={**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.log.read_text().splitlines() if self.log.exists() else []

    def formatted(self, calls, path):
        return f"ruff format --quiet {path}" in calls

    def test_a_ruff_format_section_in_pyproject_opts_the_repo_in(self):
        root = self.repo("a", {"pyproject.toml": "[tool.ruff.format]\nquote-style = 'double'\n"})
        path = self.module(root)
        self.assertTrue(self.formatted(self.fire(path), path))

    def test_a_format_section_in_ruff_toml_opts_the_repo_in(self):
        root = self.repo("a", {"ruff.toml": "line-length = 100\n\n[format]\n"})
        path = self.module(root)
        self.assertTrue(self.formatted(self.fire(path), path))

    def test_a_ruff_format_pre_commit_hook_opts_the_repo_in(self):
        root = self.repo(
            "a", {".pre-commit-config.yaml": "repos:\n  - hooks:\n      - id: ruff-format\n"}
        )
        path = self.module(root)
        self.assertTrue(self.formatted(self.fire(path), path))

    def test_a_makefile_that_runs_ruff_format_opts_the_repo_in(self):
        root = self.repo("a", {"Makefile": "fmt:\n\tuv run ruff format .\n"})
        path = self.module(root)
        self.assertTrue(self.formatted(self.fire(path), path))

    def test_a_ci_workflow_that_runs_ruff_format_opts_the_repo_in(self):
        root = self.repo(
            "a", {".github/workflows/ci.yml": "steps:\n  - run: ruff format --check .\n"}
        )
        path = self.module(root)
        self.assertTrue(self.formatted(self.fire(path), path))

    def test_a_nested_project_config_opts_its_own_files_in(self):
        root = self.repo("a", {"services/api/pyproject.toml": "[tool.ruff.format]\n"})
        path = self.module(root / "services" / "api" / "src")
        self.assertTrue(self.formatted(self.fire(path), path))

    def test_a_repo_that_only_lints_with_ruff_is_not_formatted(self):
        """The shape that caused this: ruff lint adopted, ruff format never run."""
        root = self.repo("a", {"pyproject.toml": '[tool.ruff.lint]\nselect = ["E"]\n'})
        path = self.module(root)
        calls = self.fire(path)
        self.assertFalse(self.formatted(calls, path))
        self.assertIn(f"ruff check --fix --quiet {path}", calls)

    def test_a_repo_with_no_ruff_at_all_is_not_formatted(self):
        root = self.repo("a")
        path = self.module(root)
        self.assertFalse(self.formatted(self.fire(path), path))

    def test_the_edited_file_decides_the_repo_not_the_session_directory(self):
        """A session in a repo that formats must not format another repo's files."""
        formats = self.repo("formats", {"pyproject.toml": "[tool.ruff.format]\n"})
        plain = self.repo("plain")
        path = self.module(plain)
        self.assertFalse(self.formatted(self.fire(path, cwd=formats), path))

    def test_a_file_outside_any_repo_is_still_formatted(self):
        path = self.module(self.tmp / "loose")
        self.assertTrue(self.formatted(self.fire(path), path))

    def test_this_repo_still_formats_its_own_python(self):
        """This repo runs ruff-format in pre-commit, so its own edits keep formatting."""
        path = REPO_ROOT / "scripts" / "generate.py"
        self.assertTrue(self.formatted(self.fire(path), path))


if __name__ == "__main__":
    unittest.main()
