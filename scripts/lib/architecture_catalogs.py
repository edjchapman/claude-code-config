"""Region content builders for generate.py's 'architecture' target (issue #114).

docs/architecture.md is the Claude-facing reference: every catalog in it
mirrors primitives that already exist on disk, so those mirrors are
generated (from primitives.py) and only rationale prose is hand-written.
That kills a whole class of stale claim by construction — a hook the repo
wires cannot still be listed as "not yet used", and a settings key the repo
sets cannot still be listed as unset, because both lists are the *difference*
between a declared platform catalog and what is actually on disk.

Two kinds of data live here, and they are different in kind from the
primitives:

  * Facts about the Claude Code platform (its documented hook events, its
    documented settings keys). These describe the harness, not this repo,
    so nothing on disk can supply them — they are declared below with the
    date they were verified against the docs.
  * One-line glosses for the settings keys this repo sets. settings.json
    has nowhere to carry a description, so the gloss is declared beside the
    key. A key with no gloss is an error — the catalog would silently omit
    a key the repo actually sets. A gloss for a key no longer set is only a
    warning: it renders nothing, so it is untidiness rather than a wrong
    document, and failing on it would make the target unrunnable against
    any root but this one.

Per-item rationale that *does* have a source-file home does not live here:
a hook's why-note lives in its script header and is projected
(primitives.script_doc), so the "why" travels with the thing it explains.
"""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from lib import primitives
from lib.catalog_render import Verbatim, bullets, fence, table
from lib.config_common import GenerationError, load_json
from lib.primitives import Invocation


class PlatformEvent(NamedTuple):
    name: str
    fires_when: str
    matcher: str
    adopt: str = ""  # why it would be worth wiring here, if it would


EVENTS_VERIFIED_ON = "2026-12-14"

NO_MATCHER = "none (no-matcher)"

# Every hook event Claude Code documents, declared once and verified against
# the hooks reference (https://code.claude.com/docs/en/hooks.md) on
# EVENTS_VERIFIED_ON. Declared rather than derived because it describes the
# harness, not this repo — but declared *once*: the rendered count is its
# length, and the "not wired" table is this list minus whatever
# hooks/hooks.json wires today, so an event this repo adopts leaves the
# table (and takes its `adopt` note with it) without anyone deleting a
# paragraph. A wired event missing from here is an error — otherwise the
# table could no longer claim to be the complement of the docs. A matcher
# that cannot be confirmed on the next transcription says so in its own
# `matcher` string rather than in a second list.
DOCUMENTED_EVENTS = [
    PlatformEvent(
        "SessionStart",
        "a session begins or resumes",
        "start reason (`startup`, `resume`, `clear`, `compact`, `fork`)",
    ),
    PlatformEvent("Setup", "started with `--init` / `--init-only` / `--maintenance`", "CLI flag"),
    PlatformEvent(
        "UserPromptSubmit", "a prompt is submitted, before Claude processes it", NO_MATCHER
    ),
    PlatformEvent(
        "UserPromptExpansion",
        "a typed command expands into a prompt, before it reaches Claude",
        "command name",
    ),
    PlatformEvent("PreToolUse", "before a tool call executes", "tool name"),
    PlatformEvent(
        "PermissionRequest",
        "a tool call needs a permission decision",
        "tool name",
        "could feed a permission-tuning workflow",
    ),
    PlatformEvent(
        "PermissionDenied",
        "a tool call is denied by the auto-mode classifier",
        "tool name",
        "could feed a permission-tuning workflow",
    ),
    PlatformEvent(
        "PreSkillShellCommand",
        "before a loading skill's injected shell command runs (can block it)",
        "tool name (`Bash`, `PowerShell`)",
        "could run the dangerous-command guard on skill-injected commands, which skip PreToolUse",
    ),
    PlatformEvent("PostToolUse", "after a tool call succeeds", "tool name"),
    PlatformEvent("PostToolUseFailure", "after a tool call fails", "tool name"),
    PlatformEvent("PostToolBatch", "a full batch of parallel tool calls resolves", NO_MATCHER),
    PlatformEvent("Notification", "Claude Code sends a notification", "notification type"),
    PlatformEvent("MessageDisplay", "assistant message text is displayed", NO_MATCHER),
    PlatformEvent("SubagentStart", "a subagent is spawned", "agent type"),
    PlatformEvent("SubagentStop", "a subagent finishes", "agent type"),
    PlatformEvent("TaskCreated", "a task is created via `TaskCreate`", NO_MATCHER),
    PlatformEvent("TaskCompleted", "a task is marked completed", NO_MATCHER),
    PlatformEvent("Stop", "Claude finishes responding", NO_MATCHER),
    PlatformEvent(
        "StopFailure",
        "the turn ends due to an API error",
        "error type (`rate_limit`, `server_error` (includes HTTP 529 overloaded), …)",
        "matched on `rate_limit` / `server_error`, complements the `fallbackModel` chain",
    ),
    PlatformEvent(
        "Interrupt",
        "an interrupt (such as `Esc`) ends the main conversation's turn",
        "interrupt source (`user`, `session`, `system`)",
    ),
    PlatformEvent("TeammateIdle", "an agent-team teammate is about to go idle", NO_MATCHER),
    PlatformEvent(
        "InstructionsLoaded",
        "a `CLAUDE.md` / `.claude/rules/*.md` loads into context",
        "load reason (`session_start`, `path_glob_match`, …)",
    ),
    PlatformEvent(
        "ConfigChange",
        "a configuration file changes during a session",
        "configuration source",
    ),
    PlatformEvent("CwdChanged", "the working directory changes", NO_MATCHER),
    PlatformEvent("DirectoryAdded", "a working directory is added mid-session", "how it was added"),
    PlatformEvent("FileChanged", "a watched file changes on disk", "filename(s) to watch"),
    PlatformEvent("WorktreeCreate", "a worktree is being created", NO_MATCHER),
    PlatformEvent("WorktreeRemove", "a worktree is being removed", NO_MATCHER),
    PlatformEvent("PreCompact", "before context compaction", "trigger (`manual`, `auto`)"),
    PlatformEvent(
        "PostCompact", "after context compaction completes", "trigger (`manual`, `auto`)"
    ),
    PlatformEvent("PreModelSwitch", "before a model switch is applied", "canonical model name"),
    PlatformEvent("PostModelSwitch", "after the session's model changes", "canonical model name"),
    PlatformEvent(
        "Elicitation",
        "an MCP server requests user input during a tool call",
        "MCP server name",
    ),
    PlatformEvent("ElicitationResult", "a user responds to an MCP elicitation", "MCP server name"),
    PlatformEvent(
        "SessionEnd",
        "a session terminates",
        "exit reason (`clear`, `resume`, `logout`, `prompt_input_exit`, `other`)",
    ),
]

# One-line gloss per top-level key settings.json sets. Rationale longer than
# a line stays as prose next to the generated block — this is a catalog, not
# an explanation.
SETTINGS_KEY_GLOSSES = {
    "$schema": "Settings schema URL, for editor completion and validation",
    "attribution": (
        "Git commit/PR attribution text — empty `commit`/`pr` strings and "
        "`sessionUrl: false` suppress the Claude trailers"
    ),
    "fallbackModel": "Ordered fallback chain tried when the primary model is unavailable",
    "hooks": "Per-event hook configuration — generated from `hooks/hooks.json` (ADR-0001)",
    "worktree": (
        "Worktree-session config: `baseRef: head` branches from local HEAD "
        "(preserving unpushed commits); `bgIsolation: worktree` blocks Edit/Write "
        "in the main checkout until `EnterWorktree` is called"
    ),
    "statusLine": (
        "Command-based status line: git branch, dirty count and open PR, then model, "
        "context use and effort — all but the dirty count read from the stdin payload"
    ),
    "enabledPlugins": "Plugin enablement map — universal plugins only, some deliberately `false`",
    "extraKnownMarketplaces": "Extra plugin marketplaces this config expects to be available",
    "outputStyle": (
        "Output style for assistant responses — must name a style this repo ships in "
        "`output-styles/` (listed under Output Styles below; built-ins: `default`, "
        "`Proactive`, `Concise`, `Explanatory`, `Learning`; values are case-sensitive)"
    ),
    "sandbox": "Sandbox configuration (`enabled`, `autoAllowBashIfSandboxed`)",
    "tui": (
        "TUI rendering mode — `fullscreen` is the flicker-free alt-screen renderer "
        "with virtualized scrollback; `default` is the classic one. Matches `/tui`"
    ),
    "autoMemoryEnabled": "Auto-memory on/off (platform default `true`)",
    "idleCompaction": (
        "`false` stops a long conversation being compacted while it sits idle; "
        "auto-compaction at the window still runs"
    ),
    "inputNeededNotifEnabled": "Push notification when Claude is waiting on you",
    "agentPushNotifEnabled": "Push notification when Claude decides one is worth sending",
    "modelSettings": (
        "Per-model config keyed by model ID (`effortLevel`, `maxEffortLevel`, "
        "`autoCompactWindow`) — Opus 5.6, Opus 5.5 and Fable 5.2 run at `high` "
        "effort and "
        "compact on the model-tuned `auto` window"
    ),
    "syncClaudeAiSkills": (
        "`false` stops skills enabled on claude.ai from syncing into Claude Code "
        "and its always-loaded skill listing"
    ),
    "syncClaudeAiPlugins": (
        "`false` stops plugins enabled on claude.ai from downloading and loading "
        "as `<name>@synced` in signed-in sessions"
    ),
}

# The topics of the settings reference's index that this config manages. The
# catalog below is curated to them (issue #206); the rendered sentence names
# them, so the doc says what the list covers.
CURATED_SETTINGS_TOPICS = (
    "Model and responses",
    "Memory and context",
    "Hooks and automation",
    "Plugins and skills",
    "Agents, sessions, and worktrees",
)

# A curated subset of the documented top-level settings keys, with a gloss
# where the name alone is not self-explanatory. The rendered list is this
# catalog minus whatever settings.json actually sets.
#
# Inclusion rule. The reference documents far more keys than belong here, so
# "the reference has a key this catalog lacks" is not by itself a reason to
# add one. A key is listed when the reference
# (https://code.claude.com/docs/en/settings-reference.md) documents it as a
# top-level key and every test below holds, each read off that page:
#
#   1. Topic: its index Topic is one of CURATED_SETTINGS_TOPICS.
#   2. Scope: its index Scope is neither `Managed` nor `Global config`, so a
#      user settings file can set it.
#   3. Current: its entry does not call it deprecated or removed.
#   4. Personal: it is a choice one developer makes for themselves. Its entry
#      does not present it as a control an organisation applies to its users
#      (allowlists and denylists, "for your organization"), nor as provider
#      or credential plumbing.
#
# One exception: a key settings.json sets stays listed whatever its topic, so
# that unsetting it moves it into the rendered list instead of out of the doc.
#
# A listed key that stops passing (removed, deprecated, made managed-only) is
# as much a mismatch as a passing key that is missing. Verified against the
# reference on 2026-12-14.
DOCUMENTED_SETTINGS_KEYS = {
    # Model and responses
    "alwaysThinkingEnabled": "",
    "effortLevel": "legacy default reasoning effort, ignored on Opus 5.5+",
    "fallbackModel": "",
    "fastMode": "faster Opus output, default `false`",
    "language": "response language preference",
    "model": "",
    "modelSettings": "",
    "outputStyle": "",
    "promptCacheTtl": "main-conversation prompt cache TTL, `5m` or `1h`",
    "showThinkingSummaries": "show full thinking summaries when expanded, default `false`",
    "subagentPromptCacheTtl": "subagent prompt cache TTL, default `5m`",
    "switchModelsOnFlag": "switch to the fallback model, or pause, when a request is flagged",
    "ultracode": "plan a workflow for each substantive task unasked",
    # Memory and context
    "autoCompactEnabled": "`false` stops automatic compaction near the context limit",
    "autoCompactWindow": "context fill point that triggers auto-compaction, minimum 100000 tokens",
    "autoMemoryDirectory": "custom auto-memory storage dir",
    "autoMemoryEnabled": "auto-memory on/off, default `true`",
    "bashOutputMaxChars": "inline Bash output limit, default 30000",
    "claudeMdExcludes": "glob patterns of `CLAUDE.md` files to skip",
    "env": "",
    "fileCheckpointingEnabled": "`false` stops the file snapshots `/rewind` restores from",
    "idleCompaction": "`false` stops compaction of idle long sessions",
    "plansDirectory": "where plan-mode plan files are written",
    "precomputeCompactionEnabled": "`false` stops writing the compaction summary in the background",
    "skillListingBudgetFraction": "share of the context window for the skill listing, default 1%",
    "skillListingMaxDescChars": "per-skill description cap in the listing, default 1536",
    # Hooks and automation
    "disableAllHooks": "turn off hooks, the custom status line and the file-suggestion command",
    "enableWorkflows": "turn dynamic workflows on or off",
    "hooks": "",
    "workflowKeywordTriggerEnabled": '`false` stops the word "ultracode" starting a workflow',
    "workflowSizeGuideline": "agent count a dynamic workflow aims for, default `medium`",
    # Plugins and skills
    "disableBundledSkills": "hide bundled skills like `/code-review`, `/loop`",
    "enabledPlugins": "",
    "extraKnownMarketplaces": "",
    "skillOverrides": "",
    "syncClaudeAiPlugins": "",
    "syncClaudeAiSkills": "",
    # Agents, sessions, and worktrees
    "agent": "start every session as a named subagent",
    "crossSessionInbound": "`accept`, `hold` or `refuse` messages from other sessions",
    "isolatePeerMachines": "ask before messages reach sessions on other machines",
    "teammateMode": "display mode for agent-team teammates, default `in-process`",
    "worktree": "",
    # Set by settings.json, from topics outside the curated ones
    "agentPushNotifEnabled": "",
    "attribution": "",
    "inputNeededNotifEnabled": "",
    "sandbox": "",
    "statusLine": "",
    "tui": "",
}


def _hooks(root: Path) -> str:
    bindings = primitives.hook_bindings(root)
    items = []
    for binding in bindings:
        # Script summaries are written as headline comments; some end in a
        # full stop and some don't, and the bullet needs exactly one.
        summary = Verbatim(binding.summary.rstrip("."))
        item = [f"**{binding.label}** → `scripts/hooks/{binding.script}`: ", summary, "."]
        if binding.why:
            item += [" _Why:_ ", Verbatim(binding.why)]
        items.append(item)
    lead = (
        f"Wired in [`hooks/hooks.json`](../hooks/hooks.json) — "
        f"{len(bindings)} bindings across {len({b.event for b in bindings})} events:"
    )
    parts = [lead, bullets(items)]
    non_hooks = [s for s in primitives.hook_scripts(root, bindings) if s.non_hook is not None]
    if non_hooks:
        parts.append(
            "Not runtime hooks, though they live beside them (declared in `NON_HOOK_SCRIPTS`, "
            "`scripts/lib/primitives.py`):"
        )
        parts.append(
            bullets(
                [
                    (
                        f"`scripts/hooks/{s.name}`: ",
                        Verbatim(s.summary.rstrip(".")),
                        f" — {s.non_hook}",
                    )
                    for s in non_hooks
                ]
            )
        )
    return "\n\n".join(parts)


def _unwired_events(root: Path) -> str:
    wired = {binding.event for binding in primitives.hook_bindings(root)}
    documented = {event.name for event in DOCUMENTED_EVENTS}
    undocumented = sorted(wired - documented)
    if undocumented:
        raise GenerationError(
            f"hooks/hooks.json wires event(s) {undocumented} absent from DOCUMENTED_EVENTS in "
            f"lib/architecture_catalogs.py — add them (verified against the hooks reference) "
            f"or the unwired-events table stops being the complement of the docs"
        )
    unwired = [event for event in DOCUMENTED_EVENTS if event.name not in wired]
    lead = (
        f"Claude Code documents **{len(DOCUMENTED_EVENTS)}** hook events; this repo wires "
        f"{len(wired)} of them above. Documented events it does not wire, with their matcher "
        f"field as confirmed against the docs on {EVENTS_VERIFIED_ON}:"
    )
    grid = table(
        ["Event", "Fires when", "Matcher field"],
        [[f"`{e.name}`", e.fires_when, e.matcher] for e in unwired],
    )
    parts = [lead, grid]
    # Events sharing a rationale are named together rather than repeating it.
    grouped: dict[str, list[str]] = {}
    for event in unwired:
        if event.adopt:
            grouped.setdefault(event.adopt, []).append(event.name)
    if grouped:
        notes = [
            " / ".join(f"**`{name}`**" for name in names) + f" {adopt}"
            for adopt, names in grouped.items()
        ]
        parts.append("Most useful to adopt here: " + "; ".join(notes) + ".")
    return "\n\n".join(parts)


def _settings_keys(root: Path) -> tuple[str, list[str]]:
    keys = list(load_json(root / "settings.json"))
    missing = [key for key in keys if key not in SETTINGS_KEY_GLOSSES]
    if missing:
        raise GenerationError(
            f"settings.json key(s) {missing} have no gloss — add one to "
            f"SETTINGS_KEY_GLOSSES in lib/architecture_catalogs.py"
        )
    warnings = [
        f"SETTINGS_KEY_GLOSSES describes `{key}`, which settings.json no longer sets"
        for key in SETTINGS_KEY_GLOSSES
        if key not in keys
    ]
    return bullets([f"**`{key}`**: {SETTINGS_KEY_GLOSSES[key]}" for key in keys]), warnings


def _unset_settings_keys(root: Path) -> str:
    set_keys = set(load_json(root / "settings.json"))
    unset = [key for key in sorted(DOCUMENTED_SETTINGS_KEYS) if key not in set_keys]
    rendered = ", ".join(
        f"`{key}`"
        + (f" ({DOCUMENTED_SETTINGS_KEYS[key]})" if DOCUMENTED_SETTINGS_KEYS[key] else "")
        for key in unset
    )
    topics = "; ".join(CURATED_SETTINGS_TOPICS)
    return (
        "Other documented keys this repo does **not** set (available as opt-ins). The list "
        "is curated, not the whole settings reference: it covers keys one developer can set "
        f"for themselves, under the reference topics this config manages ({topics}): "
        f"{rendered}."
    )


def _skills(root: Path) -> str:
    skills = primitives.skills(root)
    domain = [s for s in skills if not s.workflow]
    workflow = [s for s in skills if s.workflow]

    def workflow_item(skill: primitives.Skill) -> tuple[str, ...]:
        mark = ""
        if skill.invocation is Invocation.USER_ONLY:
            mark = " **User-only.**"
        elif skill.invocation is Invocation.SCHEDULED:
            mark = f" **Schedulable** — fired by {skill.scheduled_by}."
        return (f"`/{skill.name}`: ", Verbatim(skill.description), mark)

    return "\n\n".join(
        [
            "**Domain-knowledge skills** — Claude loads these automatically when the "
            "conversation matches their `description:`:",
            bullets([(f"`{s.name}`: ", Verbatim(s.description)) for s in domain]),
            "**Workflow skills** — invoked as `/<name>`; those without "
            "`disable-model-invocation` can also be auto-invoked by Claude:",
            bullets([workflow_item(s) for s in workflow]),
        ]
    )


def _rules(root: Path) -> str:
    return bullets(
        [
            (
                f"`{rule.name}`: ",
                Verbatim(", ".join(rule.headings)),
                f" ({', '.join(f'`{p}`' for p in rule.paths)})",
            )
            for rule in primitives.rules(root)
        ]
    )


def _output_styles(root: Path) -> str:
    return bullets(
        [
            (f"`{style.name}` (`output-styles/{style.file}`): ", Verbatim(style.description))
            for style in primitives.output_styles(root)
        ]
    )


def _settings_templates(root: Path) -> str:
    templates = primitives.settings_templates(root)
    lead = f"Available templates ({len(templates)}):"
    return lead + "\n\n" + bullets([(f"`{t.name}`: ", Verbatim(t.description)) for t in templates])


def _mcp_templates(root: Path) -> str:
    items = []
    for name, servers in primitives.mcp_templates(root):
        wired = ", ".join(f"`{server}`" for server in servers) or "**no MCP server** (opt-in)"
        items.append(f"`{name}`: {wired}")
    return "Available MCP templates:\n\n" + bullets(items)


def _cli_scripts(root: Path) -> str:
    def item(script: primitives.CliScript) -> tuple[str, ...]:
        # Only worth showing the invocation when it is not just the filename
        # (explain-error.sh is meant to be piped into, and reads oddly bare).
        call = f" — invoke as `{script.usage}`" if script.usage != script.name else ""
        return (f"`{script.name}`: ", Verbatim(script.summary), call)

    return bullets([item(script) for script in primitives.cli_scripts(root)])


def build_regions(root: Path) -> tuple[dict[str, str], list[str]]:
    """Render every docs/architecture.md region; returns (regions, warnings)."""
    settings_keys, warnings = _settings_keys(root)
    regions = {
        "arch-hooks": _hooks(root),
        "arch-unwired-events": _unwired_events(root),
        "arch-settings-keys": settings_keys,
        "arch-unset-settings-keys": _unset_settings_keys(root),
        "arch-skills": _skills(root),
        "arch-rules": _rules(root),
        "arch-output-styles": _output_styles(root),
        "arch-settings-templates": _settings_templates(root),
        "arch-mcp-templates": _mcp_templates(root),
        "arch-cli-scripts": _cli_scripts(root),
    }
    return {name: fence(content) for name, content in regions.items()}, warnings
