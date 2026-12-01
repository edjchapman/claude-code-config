#!/usr/bin/env python3
"""Pull-request mode for a usage review: everything the skill must not improvise.

Usage:
  proposals.py marker
  proposals.py target PATH
  proposals.py status --report FILE --signal KEY [KEY ...] < labelled-prs.json
  proposals.py worktree --report FILE --signal KEY [KEY ...]
  proposals.py check --worktree DIR
  proposals.py body --report FILE --signal KEY [KEY ...]

A usage review opens pull requests only in an opted-in repo: one that commits
a marker file, .claude/usage-review (ADR-0004). This script reads that marker,
decides whether a proposal may become a pull request, and builds what a pull
request publishes about usage (its branch name and its whole body) from the
signal script's aggregates, so neither is written freely.

Every command takes --repo DIR (default: the current directory) and exits
0 for yes, 1 for no (the reason is printed), 3 when the repo has not opted in.

--report FILE is the output of `signals.py measure --public --format json`;
no other report is accepted. --signal names one figure in it by its path of
keys, each key one argument: `--signal efficiency tool_failures by_tool
"mcp tools" failed`.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

MARKER = ".claude/usage-review"
EVIDENCE_SCOPES = ("this-repo", "all-projects")
# What signals.py stamps on a report narrowed with --repo; one over every
# project carries no stamp.
REPORT_EVIDENCE = {"this-repo": "this repo", "all-projects": None}
SIGNAL_SECTIONS = ("efficiency", "quality_proxies")

BLOCK_BEGIN = "<!-- usage-review:proposal -->"
BLOCK_END = "<!-- /usage-review:proposal -->"
# Path keys are tool, hook and model names, none of which can hold a slash.
PATH_SEPARATOR = " / "
_WINDOW_DAYS = re.compile(r"\((\d+) days\)")

# A closed, unmerged proposal is a rejection. It stands until the signal is
# this much worse than the baseline recorded in the rejected pull request.
REJECTION_LIFTED_AT = 1.2

BRANCH_PREFIX = "usage-review/"
REPORT_ONLY = 3


class ProposalError(Exception):
    """A usage-review proposal cannot proceed; the message says why."""


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)


def repo_root(start: Path) -> Path:
    found = git(start, "rev-parse", "--show-toplevel")
    if found.returncode != 0:
        raise ProposalError(f"not inside a git repository: {start}")
    return Path(found.stdout.strip()).resolve()


class Marker(NamedTuple):
    root: Path
    evidence: str
    validation: list[str]
    off_limits: list[str]


def _string_list(config: dict, key: str) -> list[str]:
    value = config.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ProposalError(f"{MARKER}: `{key}` must be a list of strings")
    return value


def _off_limits(config: dict) -> list[str]:
    patterns = _string_list(config, "off_limits")
    for pattern in patterns:
        # Refused, not ignored: a pattern in a form that can match nothing
        # would leave the path it was written for unprotected.
        if not pattern or pattern.startswith(("/", "./")) or ".." in pattern.split("/"):
            raise ProposalError(
                f"{MARKER}: `off_limits` entry {pattern!r} must be a path relative to the "
                "repo's root, with no leading `/` or `./` and no `..`"
            )
    return patterns


def read_marker(start: Path) -> Marker | None:
    """The repo's opt-in, or None when it has not opted in.

    The marker is read from the checked-out commit, never from the working
    tree: an uncommitted file or edit is a local experiment, not the repo's
    declared policy. Unknown keys are ignored, so the format can grow without
    breaking a reader that predates the addition.
    """
    try:
        root = repo_root(start)
    except ProposalError:
        return None
    committed = git(root, "show", f"HEAD:{MARKER}")
    if committed.returncode != 0:
        return None
    try:
        config = json.loads(committed.stdout)
    except ValueError as exc:
        raise ProposalError(f"{MARKER} is not valid JSON: {exc}") from exc
    if not isinstance(config, dict):
        raise ProposalError(f"{MARKER} must hold a JSON object")
    evidence = config.get("evidence", "this-repo")
    if evidence not in EVIDENCE_SCOPES:
        raise ProposalError(f"{MARKER}: `evidence` must be one of {', '.join(EVIDENCE_SCOPES)}")
    return Marker(root, evidence, _string_list(config, "validation"), _off_limits(config))


def guarded_paths() -> list[str]:
    """Paths no proposal may change, whatever the marker says: the opt-in and these rules.

    The skill is matched by its directory's name, wherever the repo keeps it,
    so the guard is the same whether this script runs from the repo's own
    copy or from an installed one.
    """
    return [MARKER, f"*{Path(__file__).resolve().parent.name}/*"]


def off_limits_pattern(relative: str, patterns: list[str]) -> str | None:
    """The first pattern covering `relative`.

    A pattern covers the directory it names, with or without a trailing
    slash; one without is also a glob over the whole path.
    """
    for pattern in patterns:
        if relative.startswith(pattern.rstrip("/") + "/"):
            return pattern
        if not pattern.endswith("/") and fnmatch.fnmatchcase(relative, pattern):
            return pattern
    return None


def check_target(marker: Marker, path: Path) -> str:
    """The repo-relative path a proposal would change; raises when it may not become a PR."""
    resolved = path.resolve()
    if marker.root not in resolved.parents:
        raise ProposalError("the file resolves to a location outside this repo")
    relative = resolved.relative_to(marker.root).as_posix()
    tracked = git(marker.root, "--literal-pathspecs", "ls-files", "--error-unmatch", "--", relative)
    if not resolved.is_file() or tracked.returncode != 0:
        raise ProposalError(f"{relative} is not a file tracked in this repo")
    pattern = off_limits_pattern(relative, guarded_paths() + marker.off_limits)
    if pattern:
        raise ProposalError(f"{relative} is off-limits ({pattern})")
    return relative


class Figure(NamedTuple):
    path: list[str]
    value: int | float
    sessions: int


def load_report(path: Path, marker: Marker) -> dict:
    """A signal report that may be published from: public, and measured as the marker declares."""
    try:
        report = json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        raise ProposalError(f"cannot read the signal report {path}: {exc}") from exc
    if not isinstance(report, dict) or "sessions" not in report:
        raise ProposalError(f"{path} is not `signals.py measure --format json` output")
    if report.get("public") is not True:
        raise ProposalError(f"{path} was not made with `signals.py measure --public`")
    if report.get("evidence") != REPORT_EVIDENCE[marker.evidence]:
        raise ProposalError(
            f"the marker declares `{marker.evidence}` evidence and {path} was measured "
            + ("over every project" if marker.evidence == "this-repo" else "with --repo")
        )
    return report


def find_figure(report: dict, path: list[str]) -> Figure:
    """The number at `path`, with the session count of the nearest breakdown around it."""
    if path[0] not in SIGNAL_SECTIONS:
        raise ProposalError(f"a signal's path starts with one of: {', '.join(SIGNAL_SECTIONS)}")
    node: object = report
    sessions = report["sessions"]
    for key in path:
        if not isinstance(node, dict) or key not in node:
            raise ProposalError(f"no such signal in the report: {PATH_SEPARATOR.join(path)}")
        node = node[key]
        if isinstance(node, dict) and isinstance(node.get("sessions"), int):
            sessions = node["sessions"]
    if isinstance(node, bool) or not isinstance(node, (int, float)):
        raise ProposalError(f"not a number in the report: {PATH_SEPARATOR.join(path)}")
    return Figure(path, node, sessions)


def daily_model(report: dict) -> str:
    """The model that made most of the window's calls, with its share of them."""
    by_model = report["efficiency"]["context_size_per_call"]["by_model"]
    if not by_model:
        return "none"
    total = sum(entry["calls"] for entry in by_model.values())
    model, entry = max(by_model.items(), key=lambda item: (item[1]["calls"], item[0]))
    return f"{model} ({round(100 * entry['calls'] / total)}% of calls)"


def block_rows(report: dict, figure: Figure) -> dict[str, str]:
    """The fixed block's rows. Every value is copied out of the signal report.

    The next increment parses this block to judge the merged change, so its
    rows are a contract.
    """
    window = report["window"]
    return {
        "Signal": PATH_SEPARATOR.join(figure.path),
        "Baseline": str(figure.value),
        "Sessions": f"{figure.sessions} of {report['sessions']}",
        "Window": f"{window['from']} until {window['until']} ({window['days']} days)",
        "Evidence": report.get("evidence", "all projects"),
        "Daily model": daily_model(report),
    }


def parse_block(body: str) -> dict[str, str] | None:
    """{field: value} from the first proposal block in a pull-request body."""
    if BLOCK_BEGIN not in body or BLOCK_END not in body:
        return None
    block = body.split(BLOCK_BEGIN, 1)[1].split(BLOCK_END, 1)[0]
    fields = {}
    for line in block.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        # The header row and its rule are skipped by content, not position: a
        # body edited on GitHub may gain or lose blank lines.
        if len(cells) == 2 and cells[0] != "Field" and not cells[0].startswith("---"):
            fields[cells[0]] = cells[1]
    return fields


FOOTER = (
    "Opened by a usage review, which expects this change to lower the baseline above. "
    "The figures are aggregates over local session history; nothing else from that "
    "history is published here."
)


def render_body(report: dict, figure: Figure) -> str:
    """The whole pull-request body. It takes no free text: the title says what changes."""
    # The blank lines keep the table a table: without them a markdown renderer
    # may read a marker line as one more row.
    lines = [BLOCK_BEGIN, "", "| Field | Value |", "| --- | --- |"]
    lines += [f"| {field} | {value} |" for field, value in block_rows(report, figure).items()]
    return "\n".join([*lines, "", BLOCK_END, "", FOOTER, ""])


def comparable(recorded: dict[str, str], current: dict[str, str]) -> bool:
    """Whether two baselines were measured alike: the same window length and evidence.

    A count over 60 days, or over every project, is larger than one over 30
    days of one repo without anything having got worse.
    """
    days = [_WINDOW_DAYS.findall(fields.get("Window", "")) for fields in (recorded, current)]
    return bool(days[0]) and days[0] == days[1] and recorded.get("Evidence") == current["Evidence"]


def proposal_status(report: dict, figure: Figure, records: object) -> tuple[bool, str]:
    """(may this signal be proposed, why), given the labelled pull requests so far."""
    if not isinstance(records, list) or not all(isinstance(record, dict) for record in records):
        raise ProposalError(
            "stdin is not the list `gh pr list --json number,state,mergedAt,body` prints"
        )
    bar = report.get("evidence_bar_sessions", 0)
    if figure.sessions < bar:
        return False, f"skip: under the evidence bar (sessions: {figure.sessions}, bar: {bar})"
    current = block_rows(report, figure)
    earlier = sorted(
        (
            (record, fields)
            for record in records
            if (fields := parse_block(record.get("body") or ""))
            and fields.get("Signal") == current["Signal"]
        ),
        key=lambda item: item[0].get("number", 0),
    )
    for record, _ in earlier:
        if record.get("state") == "OPEN":
            return False, f"skip: already proposed in #{record.get('number')}"
    if not earlier:
        return True, "new: no open or rejected proposal names this signal"
    # The latest decision is the one in force: a proposal merged after an
    # earlier rejection means the owner changed their mind.
    record, recorded = earlier[-1]
    number = record.get("number")
    if record.get("state") == "MERGED" or record.get("mergedAt"):
        return True, f"propose: the latest proposal for this signal, #{number}, was merged"
    if not comparable(recorded, current):
        return False, (
            f"skip: rejected in #{number} (its baseline was measured over another window "
            "length or evidence, so the two cannot be compared)"
        )
    try:
        baseline = float(recorded.get("Baseline", ""))
    except ValueError:
        return False, f"skip: rejected in #{number} (its baseline cannot be read)"
    compared = f"baseline {recorded['Baseline']}, now {current['Baseline']}"
    if figure.value > 0 and figure.value >= REJECTION_LIFTED_AT * baseline:
        return True, f"propose: the rejection in #{number} no longer stands ({compared})"
    return False, f"skip: rejected in #{number} ({compared})"


def default_branch(root: Path) -> str:
    head = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if head.returncode != 0:
        raise ProposalError(
            "cannot tell the default branch: origin/HEAD is not set in this clone "
            "(`git remote set-head origin --auto` sets it)"
        )
    return head.stdout.strip()


def branch_name(report: dict, figure: Figure) -> str:
    """Built from the signal and the window's end, so a branch name holds only aggregates."""
    words = re.sub(r"[^a-z0-9]+", "-", " ".join(figure.path).lower()).strip("-")
    return f"{BRANCH_PREFIX}{words}-{report['window']['until']}"


def add_worktree(root: Path, branch: str) -> Path:
    """A fresh worktree on a new branch off the default branch; the clone itself is untouched.

    In global install mode ~/.claude points at the clone, so checking a branch
    out there would change the live config of every running session.
    """
    fetched = git(root, "fetch", "-q", "origin")
    if fetched.returncode != 0:
        raise ProposalError(f"git fetch origin failed: {fetched.stderr.strip()}")
    base = default_branch(root)
    path = Path(tempfile.mkdtemp(prefix="usage-review-"))
    # --no-track: a branch tracking the default branch would send a bare
    # `git push` there under push.default=upstream.
    added = git(root, "worktree", "add", "-q", "--no-track", "-b", branch, str(path), base)
    if added.returncode != 0:
        path.rmdir()
        raise ProposalError(f"git worktree add failed: {added.stderr.strip()}")
    return path


def committed_paths(marker: Marker, worktree: Path) -> tuple[str, list[str]]:
    """(branch, every path its commits change) for a proposal's worktree; raises when
    the branch may not be pushed.

    One edit can regenerate other files, and a commit can hold more than the
    working tree shows, so what is checked is the commits themselves, with
    nothing left uncommitted. Run it again straight before the push.
    """

    def git_dir(path: Path) -> Path | None:
        found = git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
        return Path(found.stdout.strip()).resolve() if found.returncode == 0 else None

    top = repo_root(worktree)
    branch = git(top, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if (
        git_dir(top) != git_dir(marker.root)
        or top == marker.root
        or not branch.startswith(BRANCH_PREFIX)
    ):
        raise ProposalError(f"{worktree} is not a usage-review worktree of this repo")
    if git(top, "status", "--porcelain").stdout.strip():
        raise ProposalError("the worktree has uncommitted changes: commit the change first")
    base = git(top, "merge-base", "HEAD", default_branch(marker.root))
    if base.returncode != 0:
        raise ProposalError("the worktree's branch does not start from the default branch")
    diff = git(top, "diff", "-z", "--name-only", "--no-renames", base.stdout.strip(), "HEAD")
    changed = sorted(path for path in diff.stdout.split("\0") if path)
    if not changed:
        raise ProposalError("the branch changes nothing")
    patterns = guarded_paths() + marker.off_limits
    refused = [
        f"{path} ({pattern})" for path in changed if (pattern := off_limits_pattern(path, patterns))
    ]
    if refused:
        raise ProposalError(f"the change touches off-limits paths: {', '.join(refused)}")
    return branch, changed


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Pull-request mode for a usage review.")
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name: str, summary: str, signal: bool = False) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=summary)
        sub.add_argument("--repo", type=Path, default=Path.cwd(), help="any path in the repo")
        if signal:
            sub.add_argument("--report", type=Path, required=True)
            sub.add_argument("--signal", nargs="+", required=True, metavar="KEY")
        return sub

    command("marker", "print the repo's opt-in")
    target = command("target", "check that a file may be changed by a proposal pull request")
    target.add_argument("path", type=Path)
    command("status", "decide a signal against the labelled pull requests on stdin", signal=True)
    command("worktree", "add a worktree on a new branch off the default branch", signal=True)
    check = command("check", "check the commits on a proposal's worktree, before a push")
    check.add_argument("--worktree", type=Path, required=True)
    command("body", "print a proposal's pull-request body", signal=True)
    args = parser.parse_args(argv)

    try:
        marker = read_marker(args.repo)
        if marker is None:
            print(f"No committed {MARKER}: this repo is report-only.", file=sys.stderr)
            return REPORT_ONLY
        if args.command == "marker":
            print(json.dumps({**marker._asdict(), "root": str(marker.root)}, indent=2))
        elif args.command == "target":
            print(check_target(marker, args.path))
        elif args.command == "check":
            branch, changed = committed_paths(marker, args.worktree)
            print("\n".join([f"branch: {branch}", *changed]))
        else:
            report = load_report(args.report, marker)
            figure = find_figure(report, args.signal)
            if args.command == "body":
                print(render_body(report, figure), end="")
            elif args.command == "worktree":
                branch = branch_name(report, figure)
                print(f"{add_worktree(marker.root, branch)}\n{branch}")
            else:
                try:
                    records = json.load(sys.stdin)
                except ValueError:
                    records = None
                proposable, reason = proposal_status(report, figure, records)
                print(reason)
                return 0 if proposable else 1
        return 0
    except ProposalError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
