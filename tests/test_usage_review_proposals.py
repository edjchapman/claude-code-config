"""Behavioural tests for skills/ccc-usage-review/proposals.py (pull-request mode, issue #183).

The seam is the script's command line. Every test runs it against a throwaway
clone of a throwaway origin, and feeds it the real output of signals.py over
fixture transcripts, so what a pull request would publish is checked end to end.
"""

import json
import pathlib
import shutil
import subprocess
import sys
import unittest

from fixtures import git
from test_usage_review_signals import UNTIL, USER_ALLOWED, SignalsCase

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "ccc-usage-review"
SCRIPT = SKILL_DIR / "proposals.py"
MARKER = ".claude/usage-review"
REPORT_ONLY = 3
BASH_PROMPTS = ("efficiency", "permission_prompts", "by_tool", "Bash", "count")


def run_script(*args, cwd, stdin=None, script=SCRIPT):
    return subprocess.run(
        [sys.executable, str(script), *map(str, args)],
        cwd=cwd,
        input=stdin,
        capture_output=True,
        text=True,
    )


class RepoCase(SignalsCase):
    """A clone of a bare origin with a few tracked files and no marker yet, beside
    the fixture transcripts a signal report is measured from."""

    def setUp(self):
        super().setUp()
        # Resolved, because macOS temp directories sit behind a symlink.
        self.tmp = pathlib.Path(self._tmp.name).resolve()
        origin = self.tmp / "origin.git"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(origin))
        self.repo = self.tmp / "clone"
        git(self.tmp, "clone", "-q", str(origin), str(self.repo))
        self.write("settings.json", "{}\n")
        self.write("checks/gate.py", "print('gate')\n")
        self.write("docs/guide.md", "# Guide\n")
        self.commit("initial")
        git(self.repo, "push", "-q", "-u", "origin", "HEAD:main")
        git(self.repo, "remote", "set-head", "origin", "main")

    def write(self, relative, content):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        return path

    def commit(self, message):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", message)

    def opt_in(self, **config):
        self.write(MARKER, json.dumps(config))
        self.commit("opt in to usage-review pull requests")

    def in_repo(self, *args, **kwargs):
        return run_script(*args, cwd=self.repo, **kwargs)

    def report(self, *args, public=True):
        """A signal report, as the skill would hand it over."""
        flags = ["--public"] if public else []
        output = self.run_script("measure", "--until", UNTIL, "--format", "json", *flags, *args)
        path = self.tmp / "report.json"
        path.write_text(output)
        return path

    def refused(self, result, reason):
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertIn(reason, result.stderr)


class MarkerTest(RepoCase):
    def test_a_repo_without_a_marker_is_report_only(self):
        result = self.in_repo("marker")

        self.assertEqual((result.returncode, result.stdout), (REPORT_ONLY, ""))

    def test_a_directory_outside_any_repo_is_report_only(self):
        result = run_script("marker", cwd=self.tmp)

        self.assertEqual((result.returncode, result.stdout), (REPORT_ONLY, ""))

    def test_a_marker_that_is_not_committed_does_not_opt_the_repo_in(self):
        self.write(MARKER, "{}")
        self.assertEqual(self.in_repo("marker").returncode, REPORT_ONLY)

        git(self.repo, "add", "-A")
        self.assertEqual(self.in_repo("marker").returncode, REPORT_ONLY)

    def test_an_uncommitted_edit_to_the_marker_changes_nothing(self):
        self.opt_in(off_limits=["checks/"])
        self.write(MARKER, json.dumps({"evidence": "all-projects"}))

        marker = json.loads(self.in_repo("marker").stdout)

        self.assertEqual((marker["evidence"], marker["off_limits"]), ("this-repo", ["checks/"]))
        self.refused(self.in_repo("target", "checks/gate.py"), "off-limits")

    def test_an_empty_marker_opts_in_with_this_repo_as_the_evidence(self):
        self.opt_in()

        result = self.in_repo("marker")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            {"root": str(self.repo), "evidence": "this-repo", "validation": [], "off_limits": []},
        )

    def test_the_marker_declares_evidence_validation_and_off_limits_paths(self):
        self.opt_in(evidence="all-projects", validation=["make check"], off_limits=["checks/"])

        marker = json.loads(self.in_repo("marker").stdout)

        self.assertEqual(marker["evidence"], "all-projects")
        self.assertEqual(marker["validation"], ["make check"])
        self.assertEqual(marker["off_limits"], ["checks/"])

    def test_a_key_this_version_does_not_know_is_ignored(self):
        self.opt_in(evidence="all-projects", added_in_a_later_version={"anything": 1})

        result = self.in_repo("marker")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["evidence"], "all-projects")

    def test_an_unknown_evidence_scope_is_an_error_not_a_default(self):
        self.opt_in(evidence="everything")

        self.refused(self.in_repo("marker"), "`evidence` must be one of this-repo, all-projects")

    def test_a_marker_that_is_not_json_is_an_error(self):
        self.write(MARKER, "evidence: all-projects\n")
        self.commit("a marker in the wrong format")

        self.refused(self.in_repo("marker"), "not valid JSON")

    def test_an_off_limits_entry_that_could_match_nothing_is_an_error(self):
        for pattern in ("./checks/", "/checks/", "docs/../checks/", ""):
            with self.subTest(pattern=pattern):
                self.opt_in(off_limits=[pattern])

                self.refused(self.in_repo("marker"), "must be a path relative to the repo's root")


class TargetTest(RepoCase):
    def setUp(self):
        super().setUp()
        self.opt_in(off_limits=["checks/", "*.lock"])

    def test_a_tracked_file_may_be_changed(self):
        result = self.in_repo("target", "docs/guide.md")

        self.assertEqual((result.returncode, result.stdout), (0, "docs/guide.md\n"))

    def test_an_untracked_file_opens_no_pull_request(self):
        self.write("notes.md", "local only\n")

        self.refused(self.in_repo("target", "notes.md"), "notes.md is not a file tracked")

    def test_a_directory_or_a_glob_is_not_a_file_to_change(self):
        for path in ("docs", "docs/*.md"):
            with self.subTest(path=path):
                self.refused(self.in_repo("target", path), "is not a file tracked in this repo")

    def test_a_symlink_from_outside_resolves_to_the_tracked_file_it_points_at(self):
        """Global install mode: ~/.claude/settings.json can be a link into the clone."""
        link = self.tmp / "home-settings.json"
        link.symlink_to(self.repo / "settings.json")

        result = self.in_repo("target", link)

        self.assertEqual((result.returncode, result.stdout), (0, "settings.json\n"))

    def test_a_tracked_symlink_that_leaves_the_repo_opens_no_pull_request(self):
        outside = self.tmp / "elsewhere.json"
        outside.write_text("{}\n")
        (self.repo / "linked.json").symlink_to(outside)
        self.commit("track a link that points outside")

        self.refused(self.in_repo("target", "linked.json"), "outside this repo")

    def test_a_path_under_an_off_limits_directory_opens_no_pull_request(self):
        self.refused(
            self.in_repo("target", "checks/gate.py"), "checks/gate.py is off-limits (checks/)"
        )

    def test_a_directory_named_without_its_slash_is_covered_all_the_same(self):
        self.opt_in(off_limits=["checks"])

        self.refused(self.in_repo("target", "checks/gate.py"), "is off-limits (checks)")

    def test_a_path_matching_an_off_limits_glob_opens_no_pull_request(self):
        self.write("deps.lock", "pinned\n")
        self.commit("add a lockfile")

        self.refused(self.in_repo("target", "deps.lock"), "off-limits (*.lock)")

    def test_the_marker_itself_is_off_limits_whatever_it_declares(self):
        self.refused(self.in_repo("target", MARKER), f"{MARKER} is off-limits")

    def test_the_skill_is_off_limits_wherever_the_script_runs_from(self):
        """A repo that tracks the skill, reviewed by its own copy or by an installed one."""
        shipped = self.repo / "skills" / "ccc-usage-review"
        shutil.copytree(SKILL_DIR, shipped, ignore=shutil.ignore_patterns("__pycache__"))
        self.commit("ship the skill from this repo")

        for script in (shipped / "proposals.py", SCRIPT):
            with self.subTest(script=script):
                result = self.in_repo("target", "skills/ccc-usage-review/SKILL.md", script=script)

                self.refused(result, "skills/ccc-usage-review/SKILL.md is off-limits")

    def test_without_a_marker_no_target_is_checked(self):
        git(self.repo, "rm", "-q", MARKER)
        self.commit("opt out")

        self.assertEqual(self.in_repo("target", "docs/guide.md").returncode, REPORT_ONLY)


class ReportTest(RepoCase):
    """Which reports the publishing commands accept."""

    def setUp(self):
        super().setUp()
        for index in range(3):
            session = self.session(f"s{index}").tool("Bash", permissionDecision=USER_ALLOWED)
            for record in session.records:
                record["cwd"] = str(self.repo)

    def publish(self, report, *signal):
        return [
            self.in_repo(command, "--report", report, "--signal", *signal, stdin="[]")
            for command in ("body", "status", "worktree")
        ]

    def test_a_report_that_was_not_made_public_is_refused(self):
        self.opt_in(evidence="all-projects")

        for result in self.publish(self.report(public=False), *BASH_PROMPTS):
            self.refused(result, "was not made with `signals.py measure --public`")
        self.assertEqual(git(self.repo, "branch", "--list", "usage-review/*"), "")

    def test_a_report_over_every_project_is_refused_where_the_marker_says_this_repo(self):
        self.opt_in()

        for result in self.publish(self.report(), *BASH_PROMPTS):
            self.refused(result, "the marker declares `this-repo` evidence")

    def test_a_report_narrowed_to_one_repo_is_refused_where_the_marker_says_all_projects(self):
        self.opt_in(evidence="all-projects")

        for result in self.publish(self.report("--repo", self.repo), *BASH_PROMPTS):
            self.refused(result, "the marker declares `all-projects` evidence")

    def test_a_report_measured_as_the_marker_declares_is_accepted(self):
        self.opt_in()

        result = self.in_repo(
            "body", "--report", self.report("--repo", self.repo), "--signal", *BASH_PROMPTS
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| Sessions | 3 of 3 |", result.stdout)
        self.assertIn("| Evidence | this repo |", result.stdout)

    def test_only_a_measured_signal_can_be_named(self):
        self.opt_in(evidence="all-projects")
        report = self.report()

        for signal, reason in (
            (("window", "days"), "a signal's path starts with one of"),
            (("sessions",), "a signal's path starts with one of"),
            (("efficiency", "permission_prompts", "by_tool", "Write", "count"), "no such signal"),
            (("efficiency", "permission_prompts", "by_tool"), "not a number in the report"),
        ):
            with self.subTest(signal=signal):
                for result in self.publish(report, *signal):
                    self.refused(result, reason)

    def test_without_a_marker_nothing_is_built(self):
        for result in self.publish(self.report(), *BASH_PROMPTS):
            self.assertEqual((result.returncode, result.stdout), (REPORT_ONLY, ""))


class WorktreeCase(RepoCase):
    """An opted-in repo whose clone is busy on a branch of its own, and one measured signal."""

    SIGNAL = ("efficiency", "permission_prompts", "by_tool", "mcp tools", "count")
    BRANCH = "usage-review/efficiency-permission-prompts-by-tool-mcp-tools-count-2026-11-19"

    def setUp(self):
        super().setUp()
        self.opt_in(evidence="all-projects", off_limits=["checks/"])
        git(self.repo, "push", "-q", "origin", "HEAD:main")
        git(self.repo, "checkout", "-q", "-b", "work-in-progress")
        session = self.session("sess-quokka", project="-Users-someone-secret-client")
        session.call(1000)
        session.tool("mcp__acme-crm__lookup", permissionDecision=USER_ALLOWED)

    def add_worktree(self, *signal):
        result = self.in_repo("worktree", "--report", self.report(), "--signal", *signal)
        if result.returncode == 0:
            self.addCleanup(shutil.rmtree, result.stdout.splitlines()[0], ignore_errors=True)
        return result

    def worktree(self):
        result = self.add_worktree(*self.SIGNAL)
        self.assertEqual(result.returncode, 0, result.stderr)
        path, branch = result.stdout.splitlines()
        self.assertEqual(branch, self.BRANCH)
        return pathlib.Path(path)

    def change(self, worktree, relative, content="changed\n", message="a change"):
        (worktree / relative).parent.mkdir(parents=True, exist_ok=True)
        (worktree / relative).write_text(content)
        git(worktree, "add", "-A")
        git(worktree, "commit", "-q", "-m", message)


class WorktreeTest(WorktreeCase):
    def test_branch_work_happens_in_a_worktree_and_the_clone_keeps_its_branch(self):
        worktree = self.worktree()

        self.assertNotEqual(worktree.resolve(), self.repo)
        self.assertEqual(git(self.repo, "rev-parse", "--abbrev-ref", "HEAD"), "work-in-progress")
        self.assertEqual(git(self.repo, "status", "--porcelain"), "")

    def test_the_branch_is_named_after_the_signal_and_the_end_of_the_window(self):
        worktree = self.worktree()

        self.assertEqual(git(worktree, "rev-parse", "--abbrev-ref", "HEAD"), self.BRANCH)

    def test_the_branch_does_not_track_the_default_branch(self):
        """A bare `git push` on a tracking branch could land on the default branch."""
        self.worktree()

        self.assertEqual(
            git(self.repo, "for-each-ref", "--format=%(upstream)", f"refs/heads/{self.BRANCH}"),
            "",
        )

    def test_the_branch_starts_from_the_default_branch_as_the_remote_has_it_now(self):
        other = self.tmp / "other-clone"
        git(self.tmp, "clone", "-q", str(self.tmp / "origin.git"), str(other))
        (other / "later.md").write_text("pushed after this clone last fetched\n")
        git(other, "add", "-A")
        git(other, "commit", "-q", "-m", "a later commit")
        git(other, "push", "-q", "origin", "HEAD:main")

        worktree = self.worktree()

        self.assertEqual(git(worktree, "rev-parse", "HEAD"), git(other, "rev-parse", "HEAD"))

    def test_a_second_worktree_for_the_same_signal_and_window_is_refused(self):
        self.worktree()

        self.refused(self.add_worktree(*self.SIGNAL), "git worktree add failed")


class CheckTest(WorktreeCase):
    def check(self, worktree):
        return self.in_repo("check", "--worktree", worktree)

    def test_the_branch_and_every_path_its_commits_change_are_listed(self):
        worktree = self.worktree()
        self.change(worktree, "settings.json", message="first")
        self.change(worktree, "docs/new.md", message="second")

        for given in (worktree, worktree / "docs"):
            with self.subTest(given=given):
                result = self.check(given)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    result.stdout.splitlines(),
                    [f"branch: {self.BRANCH}", "docs/new.md", "settings.json"],
                )

    def test_a_commit_that_also_touches_an_off_limits_path_is_refused(self):
        worktree = self.worktree()
        (worktree / "checks" / "gate.py").write_text("print('weakened')\n")
        self.change(worktree, "settings.json")

        self.refused(self.check(worktree), "off-limits paths: checks/gate.py (checks/)")

    def test_a_commit_that_deletes_an_off_limits_file_is_refused(self):
        worktree = self.worktree()
        (worktree / "checks" / "gate.py").unlink()
        self.change(worktree, "settings.json")

        self.refused(self.check(worktree), "checks/gate.py (checks/)")

    def test_a_commit_that_changes_the_marker_is_refused(self):
        worktree = self.worktree()
        self.change(worktree, MARKER, "{}")

        self.refused(self.check(worktree), f"{MARKER} ({MARKER})")

    def test_what_is_checked_is_the_commit_so_nothing_may_be_left_uncommitted(self):
        """Staged, edited or new: the working tree can differ from what a push would send."""
        for leave in ("staged", "edited", "new"):
            with self.subTest(leave=leave):
                worktree = self.worktree()
                self.change(worktree, "settings.json")
                if leave == "new":
                    (worktree / "checks" / "extra.py").write_text("print('extra')\n")
                else:
                    (worktree / "checks" / "gate.py").write_text("print('weakened')\n")
                if leave == "staged":
                    git(worktree, "add", "-A")
                    (worktree / "checks" / "gate.py").write_text("print('gate')\n")

                self.refused(self.check(worktree), "has uncommitted changes")

                git(self.repo, "worktree", "remove", "--force", str(worktree))
                git(self.repo, "branch", "-D", self.BRANCH)

    def test_a_branch_that_changes_nothing_is_refused(self):
        self.refused(self.check(self.worktree()), "the branch changes nothing")

    def test_the_clone_itself_is_never_taken_for_a_proposals_worktree(self):
        git(self.repo, "checkout", "-q", "-b", "usage-review/by-hand")
        self.write("settings.json", '{"edited": true}\n')
        self.commit("a change made in the clone")

        self.refused(self.check(self.repo), "is not a usage-review worktree of this repo")

    def test_a_worktree_on_some_other_branch_is_refused(self):
        elsewhere = self.tmp / "elsewhere"
        git(self.repo, "worktree", "add", "-q", "-b", "feature", str(elsewhere), "origin/main")
        self.change(elsewhere, "settings.json")

        self.refused(self.check(elsewhere), "is not a usage-review worktree of this repo")


class BodyTest(RepoCase):
    CANARIES = ("zebra", "hunter2", "secret-client", "quokka", "/Users", "acme-crm", "lint.sh")
    HOME = "/Users/someone/secret-client"

    def setUp(self):
        super().setUp()
        self.opt_in(evidence="all-projects")
        prompted = {"permissionDecision": USER_ALLOWED}
        for index in range(3):
            session = self.session(f"sess-quokka-{index}", project="-Users-someone-secret-client")
            session.prompt("please zebra the thing in " + self.HOME)
            session.call(1000, model="claude-opus-5-5")
            session.tool("Bash", {"command": "echo hunter2"}, **prompted)
            session.tool("mcp__acme-crm__lookup", {"query": "hunter2"}, **prompted)
            session.attachment(
                "hook_success",
                hookEvent="PostToolUse",
                hookName="PostToolUse:Bash",
                command=f"bash {self.HOME}/hooks/lint.sh hunter2",
                durationMs=40,
            )
            for record in session.records:
                record.update(cwd=self.HOME, gitBranch="quokka-feature")
        self.session("fable", project="-Users-someone-other").call(2000, model="claude-fable-5-2")

    def body(self, *signal, extra=()):
        return self.in_repo("body", "--report", self.report(), "--signal", *signal, *extra)

    def test_the_body_is_the_block_and_a_fixed_footer(self):
        result = self.body(*BASH_PROMPTS)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "<!-- usage-review:proposal -->",
                "",
                "| Field | Value |",
                "| --- | --- |",
                "| Signal | efficiency / permission_prompts / by_tool / Bash / count |",
                "| Baseline | 3 |",
                "| Sessions | 3 of 4 |",
                "| Window | 2026-10-20 until 2026-11-19 (30 days) |",
                "| Evidence | all projects |",
                "| Daily model | claude-opus-5-5 (90% of calls) |",
                "",
                "<!-- /usage-review:proposal -->",
                "",
                "Opened by a usage review, which expects this change to lower the baseline "
                "above. The figures are aggregates over local session history; nothing else "
                "from that history is published here.",
            ],
        )

    def test_the_body_takes_no_text_from_its_caller(self):
        result = self.body(*BASH_PROMPTS, extra=("--change", "zebra"))

        self.assertEqual((result.returncode, result.stdout), (2, ""))

    def test_every_value_in_the_block_is_a_field_of_the_signal_report(self):
        report = json.loads(self.report().read_text())
        result = self.body(*BASH_PROMPTS)

        rows = dict(
            [cell.strip() for cell in line.strip("|").split("|")]
            for line in result.stdout.splitlines()
            if line.startswith("| ") and "---" not in line
        )
        node = report
        for key in rows["Signal"].split(" / "):
            node = node[key]
        prompts = report["efficiency"]["permission_prompts"]["by_tool"]["Bash"]
        window = report["window"]
        self.assertEqual(rows["Baseline"], str(node))
        self.assertEqual(rows["Sessions"], f"{prompts['sessions']} of {report['sessions']}")
        self.assertEqual(
            rows["Window"], f"{window['from']} until {window['until']} ({window['days']} days)"
        )
        self.assertIn(
            rows["Daily model"].split(" ")[0],
            report["efficiency"]["context_size_per_call"]["by_model"],
        )

    def test_nothing_a_transcript_says_reaches_the_body(self):
        for signal in (
            BASH_PROMPTS,
            ("efficiency", "permission_prompts", "by_tool", "mcp tools", "count"),
            ("efficiency", "hook_latency_ms", "by_hook", "PostToolUse:Bash", "p90"),
            ("efficiency", "tool_failures", "calls"),
        ):
            with self.subTest(signal=signal):
                result = self.body(*signal)

                self.assertEqual(result.returncode, 0, result.stderr)
                for canary in self.CANARIES:
                    self.assertNotIn(canary, result.stdout)

    def test_mcp_tools_are_one_row_that_names_no_server(self):
        result = self.body("efficiency", "permission_prompts", "by_tool", "mcp tools", "count")

        self.assertIn(
            "| Signal | efficiency / permission_prompts / by_tool / mcp tools / count |",
            result.stdout,
        )
        self.assertIn("| Baseline | 3 |", result.stdout)


class TwelvePromptsCase(RepoCase):
    """Twelve Bash prompts across ten sessions, in a window that starts on 2026-10-20:
    a figure of 12, exactly at the evidence bar."""

    def setUp(self):
        super().setUp()
        self.opt_in(evidence="all-projects")
        for index in range(10):
            session = self.session(f"s{index}").call(1000)
            for _ in range(3 if index == 0 else 1):
                session.tool("Bash", permissionDecision=USER_ALLOWED)

    def record(
        self,
        number,
        state,
        baseline,
        signal=None,
        days=30,
        evidence="all projects",
        model="claude-opus-5-5",
        share=100,
        merged="2026-10-19",
        **fields,
    ):
        """A labelled pull request as `gh pr list` returns it, block written by hand."""
        body = self.block(
            **{
                "Signal": signal or " / ".join(BASH_PROMPTS),
                "Baseline": baseline,
                "Window": f"2026-09-01 until 2026-10-01 ({days} days)",
                "Evidence": evidence,
                "Daily model": f"{model} ({share}% of calls)",
            }
        )
        merged_at = f"{merged}T23:59:59Z" if state == "MERGED" else None
        return {"number": number, "state": state, "mergedAt": merged_at, "body": body, **fields}

    def block(self, **rows):
        table = "".join(f"| {field} | {value} |\n" for field, value in rows.items())
        return (
            "<!-- usage-review:proposal -->\n| Field | Value |\n| --- | --- |\n"
            f"{table}<!-- /usage-review:proposal -->\n"
        )


class StatusTest(TwelvePromptsCase):
    def status(self, *records, signal=BASH_PROMPTS, stdin=None):
        return self.in_repo(
            "status",
            "--report",
            self.report(),
            "--signal",
            *signal,
            stdin=json.dumps(records) if stdin is None else stdin,
        )

    def written_body(self):
        return self.in_repo("body", "--report", self.report(), "--signal", *BASH_PROMPTS).stdout

    def test_a_signal_no_pull_request_names_may_be_proposed(self):
        other = self.record(4, "OPEN", 5, signal="quality_proxies / interruptions / count")
        no_block = {"number": 5, "state": "OPEN", "mergedAt": None, "body": "no block"}

        result = self.status(other, no_block)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("new", result.stdout)

    def test_a_signal_seen_in_too_few_sessions_is_not_proposed(self):
        self.session("s9").tool("Edit", permissionDecision=USER_ALLOWED)

        result = self.status(signal=(*BASH_PROMPTS[:3], "Edit", "count"))

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "skip: under the evidence bar (sessions: 1, bar: 10)\n")

    def test_a_body_this_script_wrote_is_recognised_on_the_next_run(self):
        opened = {"number": 21, "state": "OPEN", "mergedAt": None, "body": self.written_body()}

        result = self.status(opened)

        self.assertEqual(result.stdout, "skip: already proposed in #21\n")

    def test_a_body_reflowed_by_an_edit_on_github_is_still_recognised(self):
        reflowed = "Some words added above.\r\n\r\n" + self.written_body().replace("\n", "\r\n")
        opened = {"number": 22, "state": "OPEN", "mergedAt": None, "body": reflowed}

        result = self.status(opened)

        self.assertEqual(result.stdout, "skip: already proposed in #22\n")

    def test_an_open_proposal_for_the_signal_is_not_duplicated(self):
        result = self.status(self.record(7, "OPEN", 10))

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "skip: already proposed in #7\n")

    def test_a_merged_proposal_does_not_block_a_further_one(self):
        result = self.status(self.record(7, "MERGED", 10))

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_rejection_stands_while_the_signal_is_under_a_fifth_worse(self):
        result = self.status(self.record(7, "CLOSED", 11))

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "skip: rejected in #7 (baseline 11, now 12)\n")

    def test_a_rejection_is_lifted_once_the_signal_is_a_fifth_worse(self):
        result = self.status(self.record(7, "CLOSED", 10))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("the rejection in #7 no longer stands (baseline 10, now 12)", result.stdout)

    def test_a_rejection_measured_differently_cannot_be_lifted_by_comparison(self):
        """Twice the days, or every project, gives a larger count with nothing worse."""
        for different in ({"days": 15}, {"evidence": "this repo"}):
            with self.subTest(**different):
                result = self.status(self.record(7, "CLOSED", 5, **different))

                self.assertEqual(result.returncode, 1)
                self.assertIn("rejected in #7", result.stdout)
                self.assertIn("cannot be compared", result.stdout)

    def test_the_latest_rejection_is_the_one_that_counts(self):
        result = self.status(self.record(7, "CLOSED", 5), self.record(9, "CLOSED", 11))

        self.assertEqual(result.returncode, 1)
        self.assertIn("rejected in #9", result.stdout)

    def test_a_merge_after_a_rejection_ends_the_rejection(self):
        result = self.status(self.record(7, "CLOSED", 12), self.record(9, "MERGED", 12))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("#9, was merged", result.stdout)

    def test_an_open_proposal_wins_over_a_lifted_rejection(self):
        result = self.status(self.record(7, "CLOSED", 5), self.record(9, "OPEN", 12))

        self.assertEqual(result.returncode, 1)
        self.assertIn("already proposed in #9", result.stdout)

    def test_anything_but_the_list_of_pull_requests_on_stdin_is_refused(self):
        for stdin in ("", "{}", '{"message": "Bad credentials"}', "[1]"):
            with self.subTest(stdin=stdin):
                self.refused(self.status(stdin=stdin), "stdin is not the list")


class VerdictTest(TwelvePromptsCase):
    """Merged proposals judged against a figure that is 12 now (issue #184)."""

    def setUp(self):
        super().setUp()
        self.out = self.tmp / "verdicts"

    def verdicts(self, *records, stdin=None, report=None):
        return self.in_repo(
            "verdicts",
            "--report",
            report or self.report(),
            "--out",
            self.out,
            stdin=json.dumps(records) if stdin is None else stdin,
        )

    def judged(self, *records, **kwargs):
        result = self.verdicts(*records, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def verdict(self, baseline, **fields):
        (entry,) = self.judged(self.record(7, "MERGED", baseline, **fields))
        return entry

    def comment(self, entry):
        return pathlib.Path(entry["comment_file"]).read_text()

    def test_the_verdict_follows_the_ten_percent_margin_either_way(self):
        for baseline, expected in (
            (14, "improved"),  # 12 is 14% better
            (13, "no change"),  # 12 is 8% better
            (12, "no change"),
            (11, "no change"),  # 12 is 9% worse
            (10, "worse"),  # 12 is 20% worse
            (0, "worse"),
        ):
            with self.subTest(baseline=baseline):
                self.assertEqual(self.verdict(baseline)["verdict"], expected)

    def test_exactly_ten_percent_counts_as_moved(self):
        """99 prompts are exactly 10% under 110 and exactly 10% over 90."""
        for _ in range(87):
            self._sessions[0].tool("Bash", permissionDecision=USER_ALLOWED)

        for baseline, expected, change in (
            (110, "improved", "-10%"),
            (109, "no change", "-9%"),
            (91, "no change", "+8%"),
            (90, "worse", "+10%"),
        ):
            with self.subTest(baseline=baseline):
                entry = self.verdict(baseline)

                self.assertEqual(entry["verdict"], expected)
                self.assertIn(f"| Change | {change} |", self.comment(entry))

    def test_the_change_shown_never_overstates_the_move(self):
        """12 against 10.95 is 9.6% worse: no change, and not shown as the 10% it did not reach."""
        entry = self.verdict("10.95")

        self.assertEqual(entry["verdict"], "no change")
        self.assertIn("| Change | +9% |", self.comment(entry))

    def test_the_comment_is_a_fixed_block_and_one_fixed_sentence(self):
        entry = self.verdict(10, mergeCommit={"oid": "abc1234def"})

        self.assertEqual(entry["signal"], list(BASH_PROMPTS))
        self.assertEqual(entry["merge_commit"], "abc1234def")
        self.assertEqual(entry["comment_file"], str(self.out / "verdict-7.md"))
        self.assertEqual(
            self.comment(entry).splitlines(),
            [
                "<!-- usage-review:verdict -->",
                "",
                "| Field | Value |",
                "| --- | --- |",
                "| Verdict | worse |",
                "| Signal | efficiency / permission_prompts / by_tool / Bash / count |",
                "| Baseline | 10 |",
                "| Now | 12 |",
                "| Change | +20% |",
                "| Window | 2026-10-20 until 2026-11-19 (30 days) |",
                "| Evidence | all projects |",
                "| Daily model | claude-opus-5-5 (100% of calls) |",
                "",
                "<!-- /usage-review:verdict -->",
                "",
                "A usage review judged this merged proposal: its signal is at least 10% worse "
                "than the baseline it recorded. The review proposes reverting the change, "
                "where a revert can be built and passes the repo's validation.",
            ],
        )

    def test_a_row_that_counted_nothing_is_zero(self):
        """A breakdown lists only what happened, so the best outcome is a row that has gone."""
        self._sessions[0].attachment(
            "hook_blocking_error", hookEvent="PostToolUse", hookName="PostToolUse:Edit"
        )
        for signal in (
            "efficiency / permission_prompts / by_tool / Write / count",
            "efficiency / hook_latency_ms / blocking_errors / PostToolUse:Write / count",
            "efficiency / context_size_per_call / by_model / claude-haiku-5-5 / calls",
            "quality_proxies / denied_tool_calls / by_tool / Bash / count",
            "quality_proxies / denied_tool_calls / by_kind / permission-rule",
        ):
            with self.subTest(signal=signal):
                entry = self.verdict(8, signal=signal)

                self.assertEqual(entry["verdict"], "improved")
                self.assertIn("| Now | 0 |", self.comment(entry))
                self.assertIn("| Change | -100% |", self.comment(entry))

    def test_a_figure_that_is_no_longer_in_the_report_is_not_zero(self):
        for signal in (
            # A percentile of no calls is not a context of zero tokens.
            "efficiency / context_size_per_call / by_model / claude-haiku-5-5 / p90",
            "efficiency / permission_prompts / by_tool / Write / no_such_figure",
            "efficiency / no_such_signal / count",
            "efficiency / no_such_signal",
            "quality_proxies / interruptions / no_such_figure",
        ):
            with self.subTest(signal=signal):
                entry = self.verdict(8, signal=signal)

                self.assertEqual(entry["verdict"], "inconclusive")
                comment = self.comment(entry)
                self.assertIn("| Reason | the signal is no longer in the report |", comment)
                self.assertIn("| Now | n/a |", comment)

    def test_a_window_with_too_few_sessions_does_not_spend_the_verdict(self):
        report = self.report()
        figures = json.loads(report.read_text())
        report.write_text(json.dumps({**figures, "sessions": 9}))

        (entry,) = self.judged(self.record(7, "MERGED", 100), report=report)

        self.assertIsNone(entry["verdict"])
        self.assertIn("holds 9 sessions, under the evidence bar of 10", entry["note"])

    def test_a_proposal_merged_inside_the_window_is_not_judged_yet(self):
        """The window starts on 2026-10-20, so only a merge before that day is wholly outside it."""
        for merged in ("2026-10-20", "2026-11-18"):
            with self.subTest(merged=merged):
                entry = self.verdict(10, merged=merged)

                self.assertIsNone(entry["verdict"])
                self.assertIn(f"not due: merged on {merged}", entry["note"])
        self.assertFalse(self.out.exists())

    def test_a_proposal_that_already_carries_a_verdict_is_not_judged_again(self):
        first = self.verdict(10)
        posted = [{"body": "Looks right to me."}, {"body": self.comment(first)}]

        second = self.verdict(10, comments=posted)

        self.assertEqual((second["verdict"], second["note"]), (None, "already judged"))

    def test_a_comment_that_only_mentions_the_marker_is_not_a_verdict(self):
        mentions = [
            {"body": "> <!-- usage-review:verdict -->\n\nWhat posts these?"},
            {"body": "It looks for `<!-- usage-review:verdict -->` in the comments."},
        ]

        self.assertEqual(self.verdict(10, comments=mentions)["verdict"], "worse")

    def test_a_model_that_came_into_use_part_way_through_the_window_is_inconclusive(self):
        """The fixture's 22 calls are all one model's; 15 more by another leave it 59% of them."""
        switched = self.session("switched")
        for _ in range(15):
            switched.call(1000, model="claude-fable-5-2")

        entry = self.verdict(10)

        self.assertEqual(entry["verdict"], "inconclusive")
        self.assertIn(
            "| Reason | the share of calls made by claude-opus-5-5 changed from 100% to 59% |",
            self.comment(entry),
        )

    def test_a_small_shift_between_models_does_not_stop_a_verdict(self):
        self.session("helper").call(1000, model="claude-haiku-5-5").call(
            1000, model="claude-haiku-5-5"
        )

        self.assertEqual(self.verdict(10)["verdict"], "worse")
        self.assertEqual(self.verdict(10, share=85)["verdict"], "worse")

    def test_a_change_of_daily_model_makes_the_comparison_inconclusive(self):
        entry = self.verdict(10, model="claude-fable-5-2")

        self.assertEqual(entry["verdict"], "inconclusive")
        comment = self.comment(entry)
        self.assertIn(
            "| Reason | the daily model changed from claude-fable-5-2 to claude-opus-5-5 |",
            comment,
        )
        self.assertIn("could not be compared", comment)

    def test_a_change_of_evidence_makes_the_comparison_inconclusive(self):
        entry = self.verdict(10, evidence="this repo")

        self.assertEqual(entry["verdict"], "inconclusive")
        self.assertIn(
            "| Reason | the evidence changed from this repo to all projects |", self.comment(entry)
        )

    def test_a_baseline_that_is_not_a_plain_figure_is_inconclusive_and_not_repeated(self):
        """A pull-request body can be edited by hand, and its values reach a public comment."""
        for baseline in ("lots", "inf", "nan", "1e999", "-1", "9" * 400, "<b>12</b>", ""):
            with self.subTest(baseline=baseline):
                entry = self.verdict(baseline)

                self.assertEqual(entry["verdict"], "inconclusive")
                comment = self.comment(entry)
                self.assertIn("| Baseline | unreadable |", comment)
                self.assertIn("| Reason | the recorded baseline cannot be read |", comment)
                self.assertNotIn(f"| {baseline} |", comment)
                self.assertNotIn("<b>", comment)

    def test_evidence_or_a_model_in_another_form_is_inconclusive_and_not_repeated(self):
        for fields, reason in (
            ({"evidence": "<img src=x>"}, "the recorded evidence cannot be read"),
            (
                {"evidence": "[all](https://example.invalid)"},
                "the recorded evidence cannot be read",
            ),
            ({"model": "@some-team"}, "the daily models of the two windows cannot be compared"),
            ({"model": "<details>"}, "the daily models of the two windows cannot be compared"),
            ({"share": "lots"}, "the daily models of the two windows cannot be compared"),
        ):
            with self.subTest(**fields):
                entry = self.verdict(10, **fields)

                self.assertEqual(entry["verdict"], "inconclusive")
                comment = self.comment(entry)
                self.assertIn(f"| Reason | {reason} |", comment)
                for value in fields.values():
                    self.assertNotIn(value, comment)

    def test_a_signal_in_a_form_no_report_holds_gets_no_verdict(self):
        """Its keys become arguments of the commands the skill runs for a revert."""
        for signal in (
            "efficiency / tool_failures / by_tool / $(touch canary) / failed",
            "efficiency / tool_failures / by_tool / `id` / failed",
            'efficiency / tool_failures / by_tool / "; true / failed',
            "efficiency / tool_failures / by_tool / <img src=x> / failed",
            "efficiency / tool_failures / by_tool / @some-team / failed",
            "window / days",
            "",
        ):
            with self.subTest(signal=signal):
                (entry,) = self.judged(
                    {**self.record(7, "MERGED", 10), "body": self.block(Signal=signal, Baseline=-1)}
                )

                self.assertIsNone(entry["verdict"])
                self.assertNotIn("signal", entry)
        self.assertFalse(self.out.exists())

    def test_a_merge_commit_that_is_not_a_commit_id_is_dropped(self):
        for oid in ("HEAD; true", "--help", 12, None):
            with self.subTest(oid=oid):
                self.assertIsNone(self.verdict(10, mergeCommit={"oid": oid})["merge_commit"])

    def test_a_run_over_another_window_length_does_not_spend_the_verdict(self):
        entry = self.verdict(10, days=60)

        self.assertIsNone(entry["verdict"])
        self.assertIn("its baseline covers 60 days and this window covers 30", entry["note"])

    def test_an_upstream_watch_proposal_gets_no_verdict(self):
        entry = self.verdict(10, labels=[{"name": "proposal"}, {"name": "upstream-watch"}])

        self.assertIsNone(entry["verdict"])
        self.assertIn("upstream-watch", entry["note"])
        self.assertFalse(self.out.exists())

    def test_a_pull_request_without_a_block_or_not_merged_gets_no_verdict(self):
        no_block = {"number": 3, "mergedAt": "2026-10-01T00:00:00Z", "body": "A merged change."}

        entries = self.judged(no_block, self.record(4, "CLOSED", 10))

        self.assertEqual([entry["verdict"] for entry in entries], [None, None])

    def test_every_merged_proposal_gets_its_own_entry_in_number_order(self):
        entries = self.judged(
            self.record(9, "MERGED", 10),
            self.record(5, "MERGED", 14),
            self.record(7, "MERGED", 10, merged="2026-11-01"),
        )

        self.assertEqual(
            [(entry["number"], entry["verdict"]) for entry in entries],
            [(5, "improved"), (7, None), (9, "worse")],
        )
        self.assertEqual(
            sorted(path.name for path in self.out.iterdir()), ["verdict-5.md", "verdict-9.md"]
        )

    def test_a_comment_left_by_an_earlier_run_is_cleared(self):
        self.out.mkdir()
        (self.out / "verdict-3.md").write_text("from a run that stopped early\n")

        self.judged(self.record(7, "MERGED", 10))

        self.assertEqual([path.name for path in self.out.iterdir()], ["verdict-7.md"])

    def test_nothing_from_a_transcript_reaches_a_comment(self):
        session = self.session("sess-quokka", project="-Users-someone-secret-client")
        session.prompt("please zebra the thing").tool("mcp__acme-crm__lookup", {"q": "hunter2"})

        comment = self.comment(self.verdict(10))

        for canary in ("zebra", "hunter2", "secret-client", "quokka", "acme-crm", "/Users"):
            self.assertNotIn(canary, comment)

    def test_a_report_that_may_not_be_published_from_is_refused(self):
        result = self.in_repo(
            "verdicts", "--report", self.report(public=False), "--out", self.out, stdin="[]"
        )

        self.refused(result, "was not made with `signals.py measure --public`")

    def test_anything_but_the_list_of_pull_requests_on_stdin_is_refused(self):
        for stdin in ("", "{}", "[1]"):
            with self.subTest(stdin=stdin):
                self.refused(self.verdicts(stdin=stdin), "stdin is not the list")


class ThisRepoTest(unittest.TestCase):
    """The opt-in this repo commits for itself."""

    def marker(self):
        result = run_script("marker", cwd=REPO_ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def target(self, path):
        return run_script("target", path, cwd=REPO_ROOT)

    def test_its_evidence_is_every_projects_sessions(self):
        """The config is global: it shapes sessions in every project on the machine."""
        self.assertEqual(self.marker()["evidence"], "all-projects")

    def test_its_validation_is_the_suite_claude_md_tells_contributors_to_run(self):
        validation = self.marker()["validation"]
        claude_md = (REPO_ROOT / "CLAUDE.md").read_text()
        suite = claude_md.split("```bash\n", 1)[1].split("```", 1)[0]

        self.assertEqual(validation, [line.split("  #")[0].strip() for line in suite.splitlines()])

    def test_its_safety_net_is_off_limits(self):
        safety_net = git(
            REPO_ROOT,
            "ls-files",
            ".github/workflows",
            "scripts/check-*.py",
            "scripts/lib",
            "tests/test_usage_review_*.py",
            "skills/ccc-usage-review",
        ).splitlines()
        self.assertGreater(len(safety_net), 15)

        for path in [*safety_net, "scripts/generate.py", ".pre-commit-config.yaml", MARKER]:
            with self.subTest(path=path):
                result = self.target(path)

                self.assertEqual(result.returncode, 1)
                self.assertIn("is off-limits", result.stderr)

    def test_the_config_it_ships_is_open_to_proposals(self):
        for path in ("settings.json", "hooks/hooks.json", "scripts/hooks/format-on-edit.sh"):
            with self.subTest(path=path):
                self.assertEqual(self.target(path).returncode, 0)


if __name__ == "__main__":
    unittest.main()
