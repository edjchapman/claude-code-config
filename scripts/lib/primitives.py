"""Read this repo's primitives off disk, once, for every catalog target.

A *primitive* is an agent, skill, rule, output style, hook binding,
template, or CLI script (CONTEXT.md). Both catalog renderers — README tables
(readme_catalogs.py) and the docs/architecture.md reference lists
(architecture_catalogs.py) — describe the same primitives, so they read
them through this module rather than each walking the tree. Descriptions
come back verbatim from their canonical source; anything derived (who can
invoke a skill, which trigger fires a hook) is computed here so the two
docs cannot disagree about it.

Primitives are enumerated from git-tracked files (config_common.tracked_files,
shared with the context-budget and agent-frontmatter checkers), never by a
directory scan: pre-commit runs the generator in write-and-re-stage mode, so
a scan would write a maintainer's untracked local-only skill into the public
catalogs and stage it for commit (issue #128).
"""

from __future__ import annotations

import stat
from enum import Enum
from pathlib import Path
from typing import NamedTuple

from lib.config_common import GenerationError, load_json, parse_frontmatter, tracked_files

# Skills fired by the scheduled cloud routines — today only the daily standup
# (issue #51). No frontmatter key records scheduling,
# so the routine->skill mapping is declared here. It feeds the
# who-can-invoke column, and `skills()` enforces the scheduling invariant
# (CONTEXT.md): a scheduled skill must stay model-invocable.
SCHEDULED_SKILLS = {
    "ccc-standup": "the daily standup routine (issue #51)",
}

# Routine-fired skills that live under .claude/skills/ instead: maintainer-only,
# not shipped, and in no catalog — so nothing would show the flag being added,
# and the routine would stop running without an error anywhere.
SCHEDULED_PROJECT_SKILLS = {
    "ccc-upstream-watch": "the weekly upstream-watch routine (issue #187)",
}

# The other half of the same invariant: skills that must stay user-only.
# `disable-model-invocation: true` is what keeps them out of every session's
# always-loaded context and stops Claude firing them unbidden — each one
# writes to a personal log or backlog, so an auto-fire is a side effect the
# user never asked for. Losing the flag would not make any catalog wrong
# (the column is derived), which is exactly why it needs asserting: the
# regression would be invisible in the docs.
USER_ONLY_SKILLS = frozenset({"ccc-status", "ccc-refinement", "ccc-later", "ccc-usage-review"})

# Scripts that live in scripts/hooks/ but are deliberately not hooks, with
# what runs them instead. The wired-coverage invariant (CONTEXT.md): every
# tracked script there must be fired by a hooks/hooks.json binding or be
# declared here — `hook_scripts()` fails on one that is neither, which is
# what used to catch "added the script, forgot to wire it" before the
# mention-grep checker was retired (issue #128). The note is projected into
# both catalogs, so this list is also the source of that sentence.
NON_HOOK_SCRIPTS = {
    "statusline.sh": "settings.json statusLine.command",
}


class Agent(NamedTuple):
    name: str
    description: str
    model: str


class Invocation(Enum):
    """Who can fire a skill — decided once here, rendered by every catalog."""

    USER_ONLY = "user-only"  # disable-model-invocation: true
    SCHEDULED = "scheduled"  # model-invocable and fired by a cloud routine
    MODEL = "model"


class Skill(NamedTuple):
    name: str
    description: str
    workflow: bool
    invocation: Invocation

    @property
    def scheduled_by(self) -> str:
        """The routine that fires this skill, for the catalogs' schedulable marker."""
        return SCHEDULED_SKILLS[self.name]


class Rule(NamedTuple):
    name: str
    paths: list[str]
    headings: list[str]


class HookBinding(NamedTuple):
    """One event->script wiring from hooks/hooks.json (ADR-0001)."""

    event: str
    label: str  # event, plus its matcher when it has one
    script: str
    summary: str
    why: str


class HookScript(NamedTuple):
    """One tracked script under scripts/hooks/, wired or declared non-hook."""

    name: str
    summary: str
    non_hook: str | None  # the NON_HOOK_SCRIPTS note; None when a binding fires it


class OutputStyle(NamedTuple):
    name: str  # the value `outputStyle` selects it by
    description: str
    file: str


class Template(NamedTuple):
    name: str
    description: str


class CliScript(NamedTuple):
    name: str
    usage: str
    summary: str


def _read_meta(path: Path) -> dict:
    meta = parse_frontmatter(path)
    description = meta.get("description")
    if not description or not isinstance(description, str):
        raise GenerationError(f"no description: frontmatter in {path}")
    return meta


def script_doc(path: Path) -> tuple[str, str]:
    """A script's (summary, why) from its header comment block.

    The header is the block of `#` lines under the shebang. Its first
    non-empty line is the summary the catalogs render. A paragraph opening
    `Why:` is the item's rationale — it lives here, next to the thing it
    explains, and is projected into docs/architecture.md rather than being
    restated there. Everything else in the header is implementation notes
    for whoever edits the script, and is not projected anywhere.
    """
    if not path.is_file():
        raise GenerationError(f"script not found: {path}")
    header = []
    for line in path.read_text().splitlines()[1:]:
        if not line.startswith("#"):
            break
        header.append(line.lstrip("#").strip())

    summary = next((line for line in header if line), "")
    if not summary:
        raise GenerationError(f"no header comment to describe {path}")

    why: list[str] = []
    for line in header:
        if why:
            if not line:
                break
            why.append(line)
        elif line.startswith("Why:"):
            why.append(line[len("Why:") :].strip())
    return summary, " ".join(why).strip()


def agents(root: Path) -> list[Agent]:
    result = []
    for path in tracked_files(":(glob)agents/*.md", root):
        meta = _read_meta(path)
        result.append(Agent(path.stem, meta["description"], meta.get("model", "inherit")))
    return result


def _check_scheduled_project_skills(root: Path) -> None:
    for path in tracked_files(":(glob).claude/skills/*/SKILL.md", root):
        routine = SCHEDULED_PROJECT_SKILLS.get(path.parent.name)
        if routine and parse_frontmatter(path).get("disable-model-invocation") == "true":
            raise GenerationError(
                f"scheduling invariant: project skill '{path.parent.name}' is fired by {routine} "
                f"but sets disable-model-invocation: true, which blocks scheduled tasks "
                f"from running it (v2.1.196+) and orphans the routine"
            )


def _check_name_collisions(root: Path) -> None:
    """The name-collision invariant: no agent shares its name with a skill.

    An agent is named by its file and a skill by its directory, so nothing
    stops one name meaning both, and every mention of it would then be
    ambiguous. Since the `ccc-` prefix on skills, that takes an agent named
    `ccc-*`. Called from `skills()` because every catalog target reads the
    skills, while only the README renders agents.
    """
    agent_files = {path.stem: path for path in tracked_files(":(glob)agents/*.md", root)}
    for skill_file in tracked_files(":(glob)skills/*/SKILL.md", root):
        agent_file = agent_files.get(skill_file.parent.name)
        if agent_file is not None:
            raise GenerationError(
                f"name-collision invariant: agent {agent_file.relative_to(root)} and skill "
                f"{skill_file.relative_to(root)} share the name '{skill_file.parent.name}' — "
                f"rename one, so the name means one primitive"
            )


def skills(root: Path) -> list[Skill]:
    _check_scheduled_project_skills(root)
    _check_name_collisions(root)
    result = []
    for path in tracked_files(":(glob)skills/*/SKILL.md", root):
        meta = _read_meta(path)
        name = path.parent.name
        flag = meta.get("disable-model-invocation")
        if flag not in (None, "true", "false"):
            raise GenerationError(f"unrecognised disable-model-invocation value {flag!r} in {path}")
        user_only = flag == "true"
        if user_only and name in SCHEDULED_SKILLS:
            raise GenerationError(
                f"scheduling invariant: skill '{name}' is fired by {SCHEDULED_SKILLS[name]} "
                f"but sets disable-model-invocation: true, which blocks scheduled tasks "
                f"from running it (v2.1.196+) and orphans the routine"
            )
        if not user_only and name in USER_ONLY_SKILLS:
            raise GenerationError(
                f"scheduling invariant: skill '{name}' is declared user-only "
                f"(USER_ONLY_SKILLS) but does not set disable-model-invocation: true, "
                f"so Claude can now auto-fire it and it costs always-loaded context"
            )
        # Workflow skills are the explicitly-invoked ones; on disk that is
        # exactly the set carrying an argument-hint or a
        # disable-model-invocation key. Domain skills carry neither.
        workflow = user_only or "argument-hint" in meta
        if user_only:
            invocation = Invocation.USER_ONLY
        elif name in SCHEDULED_SKILLS:
            invocation = Invocation.SCHEDULED
        else:
            invocation = Invocation.MODEL
        result.append(Skill(name, meta["description"], workflow, invocation))
    return result


def rules(root: Path) -> list[Rule]:
    result = []
    for path in tracked_files(":(glob)rules/*.md", root):
        paths = parse_frontmatter(path).get("paths") or []
        if isinstance(paths, str):
            paths = [paths]
        headings = [ln[3:].strip() for ln in path.read_text().splitlines() if ln.startswith("## ")]
        result.append(Rule(path.stem, paths, headings))
    return result


def output_styles(root: Path) -> list[OutputStyle]:
    """Every tracked output style, enforcing the style-name invariant.

    A style is selected by its frontmatter `name`, or by its file name when
    it sets none (output-styles reference, checked 2026-11-19: "The file
    name becomes the style name unless you set `name` in the frontmatter").

    The invariant: the managed `outputStyle` value in settings.json names a
    style this repo ships. Nothing else connects the two, and the platform
    reports no error for a value that matches nothing — sessions fall back
    to the default style. The comparison is case-sensitive because the
    setting's values are. A settings.json with no `outputStyle` makes no
    claim and is not checked.
    """
    result = []
    for path in tracked_files(":(glob)output-styles/*.md", root):
        meta = _read_meta(path)
        name = meta.get("name") or path.stem
        result.append(OutputStyle(name, meta["description"], path.name))

    settings = root / "settings.json"
    selected = load_json(settings).get("outputStyle") if settings.is_file() else None
    shipped = [style.name for style in result]
    if selected is not None and selected not in shipped:
        raise GenerationError(
            f"style-name invariant: settings.json sets outputStyle to {selected!r}, but the "
            f"styles shipped in output-styles/ are named {shipped} — the value must equal one "
            f"of them exactly (case-sensitive), or sessions silently run the default style"
        )
    return result


def hook_bindings(root: Path) -> list[HookBinding]:
    """Every event->script wiring in hooks/hooks.json, in file order."""
    source = root / "hooks" / "hooks.json"
    hooks = load_json(source).get("hooks")
    if not hooks:
        raise GenerationError(f"no 'hooks' key in {source}")
    result = []
    for event, entries in hooks.items():
        for entry in entries:
            matcher = entry.get("matcher")
            label = f"{event} ({matcher})" if matcher else event
            for hook in entry.get("hooks", []):
                script = hook.get("command", "").rsplit("/", 1)[-1]
                path = root / "scripts" / "hooks" / script
                _check_hook_integrity(path)
                summary, why = script_doc(path)
                result.append(HookBinding(event, label, script, summary, why))
    return result


def _check_hook_integrity(path: Path) -> None:
    """The hook-integrity invariant (CONTEXT.md): a bound script can be run.

    The harness executes a binding's script directly, so one that is missing,
    or lost its execute bit or its shebang, fails every time its event fires,
    and no catalog would look wrong. The owner execute bit is read off the
    working tree's file mode rather than asked of the OS (os.access), so the
    answer does not depend on which user runs the check; it is also the bit
    git records.
    """
    name = f"scripts/hooks/{path.name}"
    if not path.is_file():
        raise GenerationError(
            f"hook-integrity invariant: {name} is bound in hooks/hooks.json but does not exist"
        )
    if not path.stat().st_mode & stat.S_IXUSR:
        raise GenerationError(
            f"hook-integrity invariant: {name} is bound in hooks/hooks.json but is not "
            f"executable — run `chmod +x {name}`"
        )
    with path.open("rb") as script:
        if script.read(2) != b"#!":
            raise GenerationError(
                f"hook-integrity invariant: {name} is bound in hooks/hooks.json but does not "
                f"start with a shebang — the harness runs it directly, so its first line "
                f"must name an interpreter"
            )


def hook_scripts(root: Path, bindings: list[HookBinding]) -> list[HookScript]:
    """Every tracked script under scripts/hooks/, enforcing the wired-coverage invariant."""
    wired = {binding.script for binding in bindings}
    result = []
    for path in tracked_files(":(glob)scripts/hooks/*.sh", root):
        summary, _ = script_doc(path)
        non_hook = NON_HOOK_SCRIPTS.get(path.name)
        if path.name not in wired and non_hook is None:
            raise GenerationError(
                f"wired-coverage invariant: scripts/hooks/{path.name} is fired by no binding in "
                f"hooks/hooks.json — wire it there, or declare it in NON_HOOK_SCRIPTS "
                f"(lib/primitives.py) if it is deliberately not a hook"
            )
        result.append(HookScript(path.name, summary, non_hook))
    return result


def hook_triggers(bindings: list[HookBinding]) -> dict[str, str]:
    """{script name: every trigger that fires it}, for the repo-tree notes."""
    triggers: dict[str, list[str]] = {}
    for binding in bindings:
        triggers.setdefault(binding.script, []).append(binding.label)
    return {script: ", ".join(dict.fromkeys(labels)) for script, labels in triggers.items()}


def settings_templates(root: Path) -> list[Template]:
    result = []
    for path in tracked_files(":(glob)settings-templates/*.json", root):
        description = load_json(path).get("_description")
        if not description:
            raise GenerationError(f"no _description key in {path} (feeds the generated catalogs)")
        result.append(Template(path.stem, description))
    return result


def mcp_templates(root: Path) -> list[tuple[str, list[str]]]:
    """[(template name, sorted MCP server names)] — the servers it wires."""
    return [
        (path.stem, sorted(load_json(path).get("mcpServers") or {}))
        for path in tracked_files(":(glob)mcp-templates/*.json", root)
    ]


def cli_scripts(root: Path) -> list[CliScript]:
    result = []
    for path in tracked_files(":(glob)scripts/cli/*.sh", root):
        summary, _ = script_doc(path)
        usage = path.name
        for line in path.read_text().splitlines()[1:]:
            if not line.startswith("#"):
                break
            if "Usage:" in line:
                usage = line.split("Usage:", 1)[1].strip()
                break
        result.append(CliScript(path.name, usage, summary))
    return result
