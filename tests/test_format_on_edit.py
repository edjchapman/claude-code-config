"""Behavioural tests for scripts/hooks/format-on-edit.sh.

Each test runs the hook as the harness does, with a payload on stdin, against a
throwaway git repo and a stub `ruff` on PATH that records how it was called. The
real ruff and prettier are never run: the tests are about which repos get
`ruff format` and `ruff check --fix`, and which repo's local tools are used, not
about what those tools do to a file.
"""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
HOOK = REPO_ROOT / "scripts" / "hooks" / "format-on-edit.sh"

# Records "<name> <arguments>" and succeeds.
STUB = """#!/usr/bin/env bash
printf '{name} %s\\n' "$*" >> "{log}"
"""

# What the hook needs on PATH besides a formatter.
HOOK_TOOLS = ("bash", "python3", "git", "grep", "dirname", "cat")


class FormatOnEditCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.log = self.tmp / "calls.log"
        self.bin = self.tmp / "bin"
        self.stub(self.bin / "ruff", "ruff")

    def stub(self, path, name):
        """A stub executable at `path` that logs its calls as `name <arguments>`."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(STUB.format(name=name, log=self.log))
        path.chmod(0o755)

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

    def module(self, directory, name="mod.py"):
        path = pathlib.Path(directory) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n")
        return path

    def fire(self, path, cwd=None, global_ruff=True):
        """Run the hook on `path`; without `global_ruff`, no ruff is on PATH."""
        if global_ruff:
            search = f"{self.bin}:{os.environ['PATH']}"
        else:
            tools = self.tmp / "tools"
            tools.mkdir(exist_ok=True)
            for tool in HOOK_TOOLS:
                link, found = tools / tool, shutil.which(tool)
                if found is None:
                    self.skipTest(f"{tool} is not on PATH")
                if not link.exists():
                    link.symlink_to(found)
            search = str(tools)
        payload = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(path)}})
        result = subprocess.run(
            [str(HOOK)],
            input=payload,
            capture_output=True,
            text=True,
            cwd=cwd or self.tmp,
            env={**os.environ, "PATH": search},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.log.read_text().splitlines() if self.log.exists() else []

    def formatted(self, calls, path):
        return f"ruff format --quiet {path}" in calls

    def checked(self, calls, path):
        return f"ruff check --fix --quiet {path}" in calls

    # ---- ruff format: only where the repo runs it ------------------------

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
        """The shape that caused #290: ruff lint adopted, ruff format never run."""
        root = self.repo("a", {"pyproject.toml": '[tool.ruff.lint]\nselect = ["E"]\n'})
        path = self.module(root)
        calls = self.fire(path)
        self.assertFalse(self.formatted(calls, path))
        self.assertTrue(self.checked(calls, path))

    # ---- ruff check --fix: only where the repo configures ruff -----------

    def test_ruff_config_in_pyproject_opts_the_repo_into_ruff_check(self):
        for table in ("[tool.ruff]\nline-length = 100\n", "[tool.ruff.lint]\n"):
            with self.subTest(table=table):
                root = self.repo(f"a{len(table)}", {"pyproject.toml": table})
                path = self.module(root)
                self.assertTrue(self.checked(self.fire(path), path))

    def test_a_ruff_toml_opts_the_repo_into_ruff_check(self):
        for i, name in enumerate(("ruff.toml", ".ruff.toml")):
            with self.subTest(name=name):
                root = self.repo(f"a{i}", {name: "line-length = 100\n"})
                path = self.module(root)
                self.assertTrue(self.checked(self.fire(path), path))

    def test_a_ruff_lint_pre_commit_hook_opts_the_repo_into_ruff_check(self):
        hooks = {
            "plain": "      - id: ruff\n        args: [--fix]\n",
            "check": "      - id: ruff-check\n",
            "quoted": '      - id: "ruff"  # lint\n',
            "local": "      - id: lint\n        entry: uv run ruff check --fix\n",
        }
        for name, hook in hooks.items():
            with self.subTest(hook=name):
                root = self.repo(name, {".pre-commit-config.yaml": f"repos:\n  - hooks:\n{hook}"})
                path = self.module(root)
                self.assertTrue(self.checked(self.fire(path), path))

    def test_a_ruff_format_hook_alone_does_not_opt_into_ruff_check(self):
        root = self.repo(
            "a",
            {
                ".pre-commit-config.yaml": "repos:\n"
                "  - repo: https://github.com/astral-sh/ruff-pre-commit\n"
                "    hooks:\n      - id: ruff-format\n"
            },
        )
        path = self.module(root)
        calls = self.fire(path)
        self.assertTrue(self.formatted(calls, path))
        self.assertFalse(self.checked(calls, path))

    def test_a_task_runner_or_workflow_that_runs_ruff_check_opts_the_repo_in(self):
        files = {
            "Makefile": "lint:\n\tuv run ruff check .\n",
            "justfile": "lint:\n    ruff check --fix .\n",
            ".github/workflows/ci.yml": "steps:\n  - run: ruff check .\n",
        }
        for i, (rel, text) in enumerate(files.items()):
            with self.subTest(file=rel):
                root = self.repo(f"a{i}", {rel: text})
                path = self.module(root)
                self.assertTrue(self.checked(self.fire(path), path))

    def test_a_nested_ruff_toml_opts_its_own_files_into_ruff_check(self):
        root = self.repo("a", {"services/api/ruff.toml": "line-length = 100\n"})
        path = self.module(root / "services" / "api" / "src")
        self.assertTrue(self.checked(self.fire(path), path))

    # ---- both ------------------------------------------------------------

    def test_a_repo_with_no_ruff_at_all_is_left_alone(self):
        root = self.repo("a")
        path = self.module(root)
        self.assertEqual(self.fire(path), [])

    def test_the_edited_file_decides_the_repo_not_the_session_directory(self):
        """A session in a repo that uses ruff must not run it on another repo's files."""
        ruffed = self.repo("ruffed", {"pyproject.toml": "[tool.ruff.format]\n"})
        plain = self.repo("plain")
        path = self.module(plain)
        self.assertEqual(self.fire(path, cwd=ruffed), [])

    def test_a_file_outside_any_repo_is_still_formatted_and_checked(self):
        path = self.module(self.tmp / "loose")
        calls = self.fire(path)
        self.assertTrue(self.formatted(calls, path))
        self.assertTrue(self.checked(calls, path))

    def test_this_repo_still_formats_and_checks_its_own_python(self):
        """This repo runs ruff and ruff-format in pre-commit, so its own edits keep both."""
        path = REPO_ROOT / "scripts" / "generate.py"
        calls = self.fire(path)
        self.assertTrue(self.formatted(calls, path))
        self.assertTrue(self.checked(calls, path))

    # ---- local tools come from the edited file's repo --------------------

    def test_the_venv_ruff_comes_from_the_edited_files_repo(self):
        session = self.repo("session")
        self.stub(session / ".venv" / "bin" / "ruff", "session-ruff")
        target = self.repo("target", {"ruff.toml": "line-length = 100\n"})
        self.stub(target / ".venv" / "bin" / "ruff", "target-ruff")
        path = self.module(target)
        calls = self.fire(path, cwd=session, global_ruff=False)
        self.assertEqual(calls, [f"target-ruff check --fix --quiet {path}"])

    def test_the_local_prettier_comes_from_the_edited_files_repo(self):
        session = self.repo("session")
        self.stub(session / "node_modules" / ".bin" / "prettier", "session-prettier")
        target = self.repo("target")
        self.stub(target / "node_modules" / ".bin" / "prettier", "target-prettier")
        path = self.module(target, "app.js")
        calls = self.fire(path, cwd=session)
        self.assertEqual(calls, [f"target-prettier --write --log-level silent {path}"])


if __name__ == "__main__":
    unittest.main()
