<div align="center">

# Claude Code Config

**One repo that sets up [Claude Code](https://claude.ai/code) the same way on every machine and in every project — specialist agents, skills, safety hooks, and composable permission templates.**

[![Validate Config](https://github.com/edjchapman/claude-code-config/actions/workflows/validate-config.yml/badge.svg)](https://github.com/edjchapman/claude-code-config/actions/workflows/validate-config.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-config-d97757.svg)](https://claude.ai/code)

<!-- BEGIN GENERATED: counts -->

<!-- prettier-ignore-start -->

`8 specialist agents` · `19 skills` · `14 permission templates` · `7 MCP templates` · `22 lifecycle hooks` · `3 style rules` · `1 output style` · `4 CLI scripts`

<!-- prettier-ignore-end -->
<!-- END GENERATED: counts -->

[Quick start](#quick-start) · [How it works](#how-it-works) · [What's inside](#whats-inside) · [Everyday use](#everyday-use) · [Per-project setup](#per-project-setup) · [Customizing](#customizing) · [Update & uninstall](#update-and-uninstall) · [Troubleshooting](#troubleshooting)

<br/>

![Composing Django + React permissions into one project with a single command](docs/demo.gif)

<sub><code>setup-project.sh --dry-run django react</code> — two stacks compose into one merged, deny-aware permission set. <a href="https://edwardchapman.co.uk/projects/claude-code-config">Read the case study →</a></sub>

</div>

---

## Quick start

Choose **one** install path. Both give you the agents, skills, hooks, and output style.

```mermaid
flowchart TD
  start(["I want this config"]) --> q{"Will you edit it, or do you<br/>want the style rules and<br/>shared settings too?"}
  q -- "No, just use it" --> A["Path A: Plugin<br/>no clone needed"]
  q -- "Yes" --> B["Path B: Global mode<br/>clone, then setup-global.sh"]
  A --> p{"Want per-project<br/>permission templates?"}
  B --> p
  p -- "Yes" --> S["Per-project setup<br/>setup-project.sh python"]
  p -- "No" --> done(["Done"])
  S --> done
```

|                                                  | Path A — Plugin (recommended) | Path B — Global mode               |
| ------------------------------------------------ | ----------------------------- | ---------------------------------- |
| Agents, skills, hooks, output style              | Yes                           | Yes                                |
| Style rules (`rules/`)                           | No — plugins cannot ship them | Yes                                |
| Shared `settings.json` (plugins on, status line) | No                            | Yes — mirrored, personal keys kept |
| Author's global `CLAUDE.md`                      | No                            | Yes — read it first (see step 1)   |
| Needs a local clone                              | No                            | Yes                                |
| Updates arrive by                                | `claude plugin update`        | `git pull`                         |
| Best for                                         | Trying it, or using it as-is  | Forking and customizing            |

### Before you start

| You need             | Check it with       | Needed for                   |
| -------------------- | ------------------- | ---------------------------- |
| Claude Code CLI      | `claude --version`  | Both paths                   |
| Git                  | `git --version`     | Path B and per-project setup |
| Bash and Python 3.8+ | `python3 --version` | Path B and per-project setup |
| macOS, Linux, or WSL | —                   | Path B and per-project setup |

On Windows, run everything inside [WSL](https://docs.microsoft.com/en-us/windows/wsl/install); Git Bash is untested, and symlinks made in WSL are invisible to native Windows apps.

### Path A — Plugin

**1. Install.** Run these in a terminal:

```bash
claude plugin marketplace add edjchapman/claude-code-config
claude plugin install claude-code-config
```

Inside a Claude Code session the same commands are `/plugin marketplace add edjchapman/claude-code-config` and `/plugin install claude-code-config`.

**2. Verify.**

```bash
claude plugin list    # claude-code-config appears, enabled
```

Then start a **new** session with `claude` and run `/agents`: `bug-resolver` and the other specialists are listed. Type `/ccc` and the skills (`ccc-commit`, `ccc-pr`, …) autocomplete.

That is the whole install. For permission templates, continue to [Per-project setup](#per-project-setup).

### Path B — Global mode

> [!NOTE]
> `setup-global.sh` puts symlinks at `~/.claude/agents`, `skills`, `rules`, `output-styles`, and `CLAUDE.md`. **Nothing of yours is deleted:** a real folder or file already at one of those paths is moved beside it as `<name>.backup.<timestamp>`. `~/.claude/settings.json` is merged: keys this repo manages are overwritten, your own keys (`model`, `permissions`, personal plugins) are kept.

**1. Review what you are installing.** Skim [`home/CLAUDE.md`](home/CLAUDE.md), which becomes your global instruction file. It is written for the author's machine, so fork and edit it if it does not fit yours. Then keep a copy of your current settings:

```bash
cp ~/.claude/settings.json ~/.claude/settings.json.before-ccc 2>/dev/null
```

**2. Clone** to a path with no spaces in it (the hooks locate the repo through that path):

```bash
git clone https://github.com/edjchapman/claude-code-config.git ~/claude-code-config
```

Every command below assumes `~/claude-code-config`. If you cloned elsewhere, substitute your path.

**3. Run the global setup.**

```bash
~/claude-code-config/scripts/setup-global.sh
```

It finishes with:

```text
Global Claude Code config set up successfully!

  ~/.claude/agents          -> /Users/you/claude-code-config/agents
  ~/.claude/skills          -> /Users/you/claude-code-config/skills
  ~/.claude/rules           -> /Users/you/claude-code-config/rules
  ~/.claude/output-styles   -> /Users/you/claude-code-config/output-styles
  ~/.claude/settings.json   <- mirrored from /Users/you/claude-code-config/settings.json
  ~/.claude/CLAUDE.md       -> /Users/you/claude-code-config/home/CLAUDE.md
```

**4. Verify.** Start a **new** session with `claude` and run `/agents`: `bug-resolver` and the other specialists are listed. Type `/ccc` and the skills autocomplete.

The setup is safe to re-run at any time; re-running is also how you apply a settings change. To back out, see [Update and uninstall](#update-and-uninstall).

---

## How it works

Claude Code reads configuration from `~/.claude/` (every project) and `.claude/` (one project). Hand-copying agents, commands, and permission lists between machines and repos makes them drift. This repo is the single canonical copy, and everything else points back at it.

```mermaid
flowchart LR
  repo["claude-code-config<br/>(the one canonical copy)"]
  subgraph plugin["Path A: plugin"]
    pl["agents, skills, hooks,<br/>output style"]
  end
  subgraph home["Path B: ~/.claude"]
    direction TB
    links["agents, skills, rules,<br/>output-styles, CLAUDE.md<br/>(symlinks)"]
    set["settings.json<br/>(mirrored real file)"]
  end
  subgraph proj["Each project"]
    direction TB
    pc[".claude/agents, skills, rules<br/>(symlinks)"]
    sl[".claude/settings.local.json<br/>(generated permissions)"]
    mcp[".mcp.json<br/>(generated MCP servers)"]
  end
  repo -- "claude plugin install" --> pl
  repo -- "setup-global.sh" --> links
  repo -- "sync-global-settings.py" --> set
  repo -- "setup-project.sh" --> proj
```

### What changes on your machine

| Location                                                      | What it becomes                                                   | Made by                      |
| ------------------------------------------------------------- | ----------------------------------------------------------------- | ---------------------------- |
| `~/.claude/{agents,skills,rules,output-styles}`               | Symlinks into the clone                                           | `setup-global.sh`            |
| `~/.claude/CLAUDE.md`                                         | Symlink to `home/CLAUDE.md`                                       | `setup-global.sh`            |
| `~/.claude/settings.json`                                     | Real file: repo keys merged with yours                            | `sync-global-settings.py`    |
| `<project>/.claude/{agents,skills,rules}`                     | Symlinks into the clone (`rules` only when the plugin is enabled) | `setup-project.sh`           |
| `<project>/.claude/settings.local.json`                       | Generated permissions                                             | `setup-project.sh`           |
| `<project>/.mcp.json`                                         | Generated MCP servers, when a stack has any                       | `setup-project.sh`           |
| `<project>/Makefile`, `scripts/`, `.githooks/`, `.github/`, … | Copied files that the project then owns                           | `setup-project.sh --tooling` |

`~/.claude/settings.json` is deliberately **not** a symlink, so settings Claude Code writes at runtime never land in this repo ([ADR-0002](docs/adr/0002-mirror-settings-json-instead-of-symlinking.md)). The repo pins no `model`; you keep your account default.

### How a change reaches you

| You change                            | It takes effect                                                                  |
| ------------------------------------- | -------------------------------------------------------------------------------- |
| An agent, skill, rule, or hook script | Immediately in global mode — they are symlinked                                  |
| `settings.json` or `hooks/hooks.json` | After re-running `setup-global.sh`; a session-start warning tells you it drifted |
| Anything, when installed as a plugin  | When you update the plugin                                                       |
| A permission or MCP template          | After re-running `setup-project.sh` in each project; `--check` reports drift     |
| The tooling layer                     | Never automatically — it was copied, so re-run the install                       |

---

## What's inside

Everything is either something you **invoke** or something that **activates by itself**:

|             | Active (you invoke)                               | Passive (auto-activates)                                                     |
| ----------- | ------------------------------------------------- | ---------------------------------------------------------------------------- |
| **What**    | Specialist agents, workflow skills, CLI scripts   | Domain skills, rules, hooks                                                  |
| **How**     | `@name`, `/name`, or shell command                | Skills load by description; rules/hooks by file patterns or lifecycle events |
| **Example** | `@bug-resolver`, `/ccc-commit`, `daily-report.sh` | `ccc-testing-patterns` loads when you write tests                            |

Each catalog below is generated from the files on disk, so it cannot go stale. Click a heading's summary line to expand it.

### Agents

Invoke with `@agent-name`. **inherit** = follows your session model (deep-reasoning agents deserve whatever you're running); **sonnet** = deliberately pinned for pattern-based mechanical work (cost routing). `@database-architect` and `@devops-engineer` are plan-mode advisors with a read-only tool pool — they analyse and design; your main session implements.

<details>
<!-- BEGIN GENERATED: agents -->

<!-- prettier-ignore-start -->

<summary><strong>8 specialist agents</strong> — click to expand</summary>

| Agent                   | Description                                                                                                                                                                                                                                                                    | Model     |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------- |
| `@bug-resolver`         | Run a bug investigation in its own context, with project memory and issue-tracker lookup, and report a root cause with proposed fixes. Use when an investigation should be dispatched separately from the current work; to diagnose in-context, use the diagnosing-bugs skill. | `inherit` |
| `@ci-debugger`          | Debug CI pipeline failures, flaky tests, and environment-only build breaks across GitHub Actions, Jenkins, and CircleCI. Use when a build fails in CI but passes locally.                                                                                                      | `inherit` |
| `@database-architect`   | Design schemas, indexes, and safe migrations. Use when modeling data, planning a zero-downtime or expand-contract migration, optimizing slow queries, or reviewing an ORM change.                                                                                              | `inherit` |
| `@dependency-manager`   | Audit and upgrade dependencies across npm, pip, uv, and go modules. Use when checking for CVEs, pruning unused packages, verifying licence compatibility, or planning a major version bump.                                                                                    | `sonnet`  |
| `@devops-engineer`      | Design and harden deployment platforms — CI/CD pipelines, Docker and Kubernetes, infrastructure as code, observability. Use for pipeline design and deployment safety; for a specific red build use ci-debugger.                                                               | `inherit` |
| `@documentation-writer` | Write and refresh project documentation in the Divio system — READMEs, API docs, ADRs, runbooks, onboarding guides. Use when docs are missing, stale, or need writing from scratch.                                                                                            | `sonnet`  |
| `@performance-engineer` | Profile and optimize application performance — bottlenecks, slow queries, memory and CPU, caching. Use for planned optimization, load-testing, and scalability work; for a performance regression that needs diagnosing, use the diagnosing-bugs skill.                        | `inherit` |
| `@test-engineer`        | Write, fix, and debug tests at any level — backend unit and integration, frontend components and hooks, Playwright end-to-end specs, fixtures, and flaky tests. Use after building a feature or fixing a bug.                                                                  | `inherit` |

<!-- prettier-ignore-end -->
<!-- END GENERATED: agents -->

> **Provided by enabled plugins or bundled commands instead:** general code review (`pr-review-toolkit:code-reviewer`, `feature-dev:code-reviewer`), spec/architecture (`feature-dev:code-architect`), simplification (`code-simplifier`), PR review bundling (`pr-review-toolkit:review-pr`), security audits (bundled `/security-review`), complex git operations (`ccc-git-workflow` skill). Custom versions were retired in favour of these — see [docs/extending.md](docs/extending.md) for the full retirement table.

</details>

### Workflow Skills

Invoke with `/<name>`. Skills with a "Use when…" clause can also be auto-invoked by Claude from plain English (e.g. "commit my staged work" → `/ccc-commit`); user-only ones set `disable-model-invocation: true`. `/ccc-standup` and `/ccc-eow-review` can additionally be fired by a scheduled routine. All skills live in `skills/<name>/SKILL.md`.

<details>
<!-- BEGIN GENERATED: workflow-skills -->

<!-- prettier-ignore-start -->

<summary><strong>12 workflow skills</strong> — click to expand</summary>

| Skill                | Description                                                                                                                                                                                                                           | Who Can Invoke             |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- |
| `/ccc-adr`           | Record a technical decision as an Architecture Decision Record. Use when weighing a framework, library, database, or schema-migration trade-off, or when asked for an ADR.                                                            | you or Claude              |
| `/ccc-commit`        | Analyze staged changes and write a conventional commit message. Use when staged changes are ready to commit or a message needs wording.                                                                                               | you or Claude              |
| `/ccc-eow-review`    | Summarize the full week's work across Git, GitHub, and Jira into end-of-week review notes. Use when wrapping up the week.                                                                                                             | you or Claude              |
| `/ccc-hotfix`        | Ship an urgent production fix — minimal change, targeted tests, PR. Use when the user says "hotfix" or describes a bug that has to reach main now.                                                                                    | you or Claude              |
| `/ccc-later`         | Create a "Later" backlog item (Learn / Research / Do / Read) from a configurable template.                                                                                                                                            | you only                   |
| `/ccc-mkdocs-style`  | Install or refresh the shared MkDocs Material style layer (Ink & Indigo on warm paper). Use when setting up or restyling a docs project.                                                                                              | you or Claude              |
| `/ccc-pr`            | Open a pull request with a well-crafted description. Use when branch work is finished and ready for review.                                                                                                                           | you or Claude              |
| `/ccc-project-setup` | Bootstrap a new repository end-to-end, or install this config's tooling into an existing one. Use when starting a new repo, or when applying the quality gate, git hooks, CI, and branch protection to a project that already exists. | you or Claude              |
| `/ccc-refinement`    | Prepare technical analysis for backlog refinement meetings.                                                                                                                                                                           | you only                   |
| `/ccc-standup`       | Summarize recent work across Git, GitHub, and Jira into a standup document. Use when asked what you worked on recently.                                                                                                               | you, Claude, or a schedule |
| `/ccc-status`        | Capture a quick status update and append it to today's daily log.                                                                                                                                                                     | you only                   |
| `/ccc-usage-review`  | Measure your Claude Code session history for where your config costs output quality or efficiency, and write a local report of ranked proposals. In a repo that has opted in, open the best of them as pull requests.                 | you only                   |

<!-- prettier-ignore-end -->
<!-- END GENERATED: workflow-skills -->

> **Provided by the harness (not in this repo):** `/review`, `/security-review`, `/init`, `/ultrareview`, `/less-permission-prompts`.

</details>

### Domain Skills

Domain knowledge Claude loads automatically based on the conversation — matched from each skill's `description:`, no explicit invocation needed.

<details>
<!-- BEGIN GENERATED: domain-skills -->

<!-- prettier-ignore-start -->

<summary><strong>7 domain skills</strong> — click to expand</summary>

| Skill                   | Description                                                                                                                                                                                                                                                               |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ccc-api-design`        | REST API conventions — resources, status codes, pagination, error shapes. Use when designing or reviewing routes, controllers, endpoints, serializers, or schemas.                                                                                                        |
| `ccc-django-patterns`   | Django app-layer and ORM conventions. Use when editing models, views, serializers, admin, managers, signals, migrations, or querysets.                                                                                                                                    |
| `ccc-docker-patterns`   | Container build, security, and caching conventions. Use when editing Dockerfiles, Compose files, build contexts, or .dockerignore.                                                                                                                                        |
| `ccc-git-workflow`      | Git branching, commits, PRs, and release workflows. Use for anything under .git, and for tricky operations — interactive rebase, cherry-picking, bisecting, reflog recovery. To resolve an in-progress merge or rebase conflict, use the resolving-merge-conflicts skill. |
| `ccc-infrastructure`    | Terraform, Kubernetes, and Helm conventions. Use when editing infrastructure modules, manifests, charts, or deployment config.                                                                                                                                            |
| `ccc-security-patterns` | Auth, input-validation, and secrets conventions. Use when writing or reviewing authentication, authorization, middleware, routes, JWT, CSRF, or CORS code; for a full audit of pending changes use /security-review.                                                      |
| `ccc-testing-patterns`  | Test structure, fixtures, factories, and mocking conventions. Use when writing or reviewing tests, or files named test\_\*, \*\_test, \*.test.\*, or \*.spec.\*.                                                                                                          |

<!-- prettier-ignore-end -->
<!-- END GENERATED: domain-skills -->

</details>

### Rules

Path-scoped style judgement (`paths` frontmatter), delivered in global mode only. Skills carry patterns, loaded on relevance; rules carry style judgement, loaded on file match. Neither enforces — enforcement is a hook or a linter, so a rule holds only what a linter cannot say.

<details>
<!-- BEGIN GENERATED: rules -->

<!-- prettier-ignore-start -->

<summary><strong>3 style rules</strong> — click to expand</summary>

| Rule               | Applies To            | Covers                      |
| ------------------ | --------------------- | --------------------------- |
| `content-style`    | `**/*.md`             | Length, Structure, Speaking |
| `python-style`     | `**/*.py`             | Errors, Types and Imports   |
| `typescript-style` | `**/*.ts`, `**/*.tsx` | Errors, Types, Files        |

<!-- prettier-ignore-end -->
<!-- END GENERATED: rules -->

</details>

### Hooks

Run automatically at lifecycle events. Defined in `hooks/hooks.json` — the source of truth ([ADR-0001](docs/adr/0001-hooks-json-is-the-source-of-truth.md)), spliced into `settings.json` for global mode. Scripts live in `scripts/hooks/` and only run when their tools are present (e.g. `ruff`, `prettier`).

<details>
<!-- BEGIN GENERATED: hooks -->

<!-- prettier-ignore-start -->

<summary><strong>22 configured hooks</strong> + opt-in — click to expand</summary>

**Configured:**

| Hook                          | Script                       | What It Does                                                                                                                          |
| ----------------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `SessionStart`                | `settings-drift-check.sh`    | Warn when ~/.claude/settings.json has drifted from the repo's settings.json                                                           |
| `SessionStart`                | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |
| `SessionStart (startup)`      | `usage-review-reminder.sh`   | Remind the owner of an opted-in repo when a usage review is due                                                                       |
| `PostToolUse (Write\|Edit)`   | `format-on-edit.sh`          | Auto-format files after Claude edits them (unified Python + JS/TS formatter)                                                          |
| `PostToolUse`                 | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |
| `PostToolUseFailure`          | `log-tool-failure.sh`        | Append failed tool calls to ~/.claude/logs/tool-failures.jsonl for pattern analysis                                                   |
| `PreToolUse (Bash)`           | `dangerous-cmd-check.sh`     | Defense-in-depth: block obviously catastrophic command patterns before they run.                                                      |
| `PreToolUse (Bash\|Monitor)`  | `shell-file-access-nudge.sh` | Nudge Claude back to Read/Edit/Write when a shell command reads or writes files in a way that skips path-scoped rules and edit hooks. |
| `PreToolUse`                  | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |
| `PreSkillShellCommand (Bash)` | `dangerous-cmd-check.sh`     | Defense-in-depth: block obviously catastrophic command patterns before they run.                                                      |
| `PreCompact`                  | `pre-compact-state.sh`       | Preserve working state before context compaction                                                                                      |
| `PostCompact`                 | `post-compact-restore.sh`    | Re-inject the pre-compaction state snapshot after context compaction completes                                                        |
| `Notification`                | `notify-attention.sh`        | Desktop notification when Claude is blocked on you (permission request or idle wait)                                                  |
| `Notification`                | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |
| `SessionEnd`                  | `session-end.sh`             | Record each session end — always a CSV row, plus a git summary in ./standups/                                                         |
| `SessionEnd`                  | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |
| `UserPromptSubmit`            | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |
| `PermissionRequest`           | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |
| `Stop`                        | `stop-check.sh`              | Run the project's check command before Claude finishes, and send failures back as a blocked stop.                                     |
| `Stop`                        | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |
| `StopFailure`                 | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |
| `SubagentStop`                | `iterm2-status.sh`           | Forward session events to iTerm2's Claude Code status integration.                                                                    |

<!-- prettier-ignore-end -->
<!-- END GENERATED: hooks -->

**Opt-in** (each invokes an LLM on every fire, so all ship disabled — enable
deliberately; ready-to-paste snippets live in [`docs/architecture.md`](docs/architecture.md)'s Hooks section):

| Hook             | Trigger                 | What It Would Do                                  |
| ---------------- | ----------------------- | ------------------------------------------------- |
| Stop             | Turn about to end       | LLM gate: blocks "done" claims with skipped tests |
| UserPromptSubmit | Before prompt sent      | LLM-evaluated check: is the prompt specific?      |
| SubagentStop     | Before subagent returns | LLM-evaluated check: did subagent complete fully? |

</details>

### Scheduled Routines

Time-based workflows run themselves — cloud routines (such as the daily standup prep, created via `/schedule`, managed at [claude.ai/code/routines](https://claude.ai/code/routines)) fire the schedulable workflow skills and deliver each run as a comment on a pinned GitHub issue thread. Their schedules, delivery targets, and gotchas live in **one place** — [`docs/architecture.md`](docs/architecture.md)'s Automation section — alongside the **automation decision table** (command hooks vs prompt hooks vs routines vs `/loop` vs headless CLI scripts).

### Settings Templates

Composable permission sets merged into `settings.local.json` — see [Per-project setup](#per-project-setup) for how to apply them.

<details>
<!-- BEGIN GENERATED: settings-templates -->

<!-- prettier-ignore-start -->

<summary><strong>14 permission templates</strong> — click to expand</summary>

| Template     | What It Allows                                                                                                     |
| ------------ | ------------------------------------------------------------------------------------------------------------------ |
| `aws`        | AWS CLI describe/validate (read-only), cfn-lint, cfn-guard, cdk synth/diff (deletion & deploy denied)              |
| `base`       | Git, GitHub CLI, file operations, WebSearch (always included)                                                      |
| `django`     | Django manage.py commands (test with --no-input --parallel=8), docker compose, make, uv run (flake8, basedpyright) |
| `docker`     | Docker build, compose, buildx, system commands                                                                     |
| `fastapi`    | uvicorn, alembic, pytest, ruff, mypy, uv, poetry, docker compose                                                   |
| `go`         | go build/test/run, golangci-lint, staticcheck, dlv, mockgen, wire                                                  |
| `java`       | Gradle, Maven, Java compilation (javac, jar)                                                                       |
| `kubernetes` | kubectl, helm, kustomize, kubectx, stern                                                                           |
| `nextjs`     | Next.js dev/build/lint, Vercel CLI, npm/yarn/pnpm, vitest, playwright                                              |
| `node`       | npm, yarn, pnpm, vitest, jest, mocha, eslint, prettier, tsc, bun                                                   |
| `python`     | pytest, mypy, ruff, black, isort, flake8, pylint, bandit, pre-commit, pip, uv, poetry                              |
| `react`      | npm, yarn, pnpm, vitest, playwright, TypeScript, eslint, prettier                                                  |
| `rust`       | cargo, rustc, rustup, rustfmt, clippy                                                                              |
| `terraform`  | terraform fmt/validate/plan/init                                                                                   |

<!-- prettier-ignore-end -->
<!-- END GENERATED: settings-templates -->

</details>

### MCP Templates

MCP server configs generated alongside `settings.local.json` when a matching template exists.

<details>
<!-- BEGIN GENERATED: mcp-templates -->

<!-- prettier-ignore-start -->

<summary><strong>7 MCP templates</strong> — click to expand</summary>

| Template  | MCP Servers   |
| --------- | ------------- |
| `aws`     | `aws-iac`     |
| `base`    | None (opt-in) |
| `django`  | None (opt-in) |
| `fastapi` | None (opt-in) |
| `nextjs`  | None (opt-in) |
| `node`    | `sqlite`      |
| `python`  | `sqlite`      |

<!-- prettier-ignore-end -->
<!-- END GENERATED: mcp-templates -->

Web/DB frameworks (`django`, `nextjs`, `fastapi`) default to PostgreSQL; generic `python` and `node` use SQLite, since there's no shared external DB to assume. The remaining stacks (`go`, `rust`, `java`, `kubernetes`, `terraform`) fall through to `base.json` — add servers manually in the project's `.mcp.json` when needed. Playwright is a first-class plugin (`playwright@claude-plugins-official`), not an MCP template.

</details>

### CLI Scripts

Headless Claude Code scripts for automation — no interactive session needed.

<details>
<!-- BEGIN GENERATED: cli-scripts -->

<!-- prettier-ignore-start -->

<summary><strong>4 CLI scripts</strong> — click to expand</summary>

| Script              | Usage                                   | What It Does                                           |
| ------------------- | --------------------------------------- | ------------------------------------------------------ |
| `daily-report.sh`   | `daily-report.sh`                       | Summarize yesterday's git activity across all projects |
| `explain-error.sh`  | `some-command 2>&1 \| explain-error.sh` | Pipe error output to Claude for explanation            |
| `review-changes.sh` | `review-changes.sh`                     | Review uncommitted changes using Claude headless mode  |
| `review-pr.sh`      | `review-pr.sh <pr-number>`              | Headless PR review                                     |

<!-- prettier-ignore-end -->
<!-- END GENERATED: cli-scripts -->

Add aliases for quick access:

```bash
alias cr='~/claude-code-config/scripts/cli/review-changes.sh'
alias cpr='~/claude-code-config/scripts/cli/review-pr.sh'
alias cdr='~/claude-code-config/scripts/cli/daily-report.sh'
alias cee='~/claude-code-config/scripts/cli/explain-error.sh'
```

</details>

### Output Styles & Sandbox

<details>
<summary><strong>Output styles</strong> — set <code>outputStyle</code> or use <code>/output-style</code></summary>

This repo ships `"outputStyle": "Scannable"` as the default in `settings.json` — a custom
augmenting style defined in [`output-styles/scannable.md`](output-styles/scannable.md).
`keep-coding-instructions: true` keeps Claude Code's coding instructions on the _full_ system
prompt; newer models get the shorter prompt, which has no such section, so there the field is
inert. `force-for-plugin: true` makes plugin installs apply it automatically. Global mode
delivers it via the `~/.claude/output-styles` symlink.

Shipped by this repo, from each style's frontmatter:

<!-- BEGIN GENERATED: output-styles -->

<!-- prettier-ignore-start -->

| Style       | Description                                                                                                                                                                                                                                                | Defined in                   |
| ----------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| `Scannable` | Full detail, displayed scannably and worded plainly — outcome first, bullets for parallel items, short paragraphs for reasoning, a turn report after a working turn, numbered options at a fork. Augments the harness defaults rather than replacing them. | `output-styles/scannable.md` |

<!-- prettier-ignore-end -->
<!-- END GENERATED: output-styles -->

Built in to Claude Code:

| Style         | When to use                                                             |
| ------------- | ----------------------------------------------------------------------- |
| `default`     | Standard task-focused responses                                         |
| `Proactive`   | Starts work right away, assuming routine decisions instead of asking    |
| `Concise`     | Leads with the result; drops preamble, narration and recaps             |
| `Explanatory` | Adds learning insights inline (good for unfamiliar codebases)           |
| `Learning`    | More guided; leaves small pieces for you to write (good for upskilling) |

Values are case-sensitive in settings — `explanatory` silently falls back to `default`
(`/output-style` itself ignores case).

In global mode, override the default per project in `.claude/settings.local.json` (e.g. `{ "outputStyle": "default" }`), or switch on the fly via `/output-style`. In plugin mode, `force-for-plugin` overrides the `outputStyle` setting, so the only way out is disabling the plugin. (`outputStyle` is a managed key, so a global override in `~/.claude/settings.json` would be reverted on the next sync — see [ADR-0002](docs/adr/0002-mirror-settings-json-instead-of-symlinking.md).)

</details>

<details>
<summary><strong>Sandbox</strong> — ships disabled by default</summary>

Sandbox mode constrains Bash execution. It ships **disabled** so the baseline config doesn't change a user's security posture when installed:

```json
"sandbox": { "enabled": false, "autoAllowBashIfSandboxed": false }
```

Opt in via local/per-project settings once you've confirmed the boundary is acceptable. `autoAllowBashIfSandboxed` reduces prompts inside sandboxed worktrees — enable deliberately; silent auto-approved Bash is exactly what shared configs should avoid.

</details>

---

## Everyday use

### "I want to…" lookup

<details open>
<summary><strong>Task → tool cheat sheet</strong></summary>

| I want to...                    | Use                               | Why                                                        |
| ------------------------------- | --------------------------------- | ---------------------------------------------------------- |
| Quick review before committing  | `/review` (bundled)               | Fast diff review, no agent overhead                        |
| Deep code review                | `pr-review-toolkit:code-reviewer` | Thorough pre-merge audit via plugin                        |
| Inline code review              | `feature-dev:code-reviewer`       | Confidence-filtered high-priority issues                   |
| Bundle PR comments for analysis | `pr-review-toolkit:review-pr`     | Gathers PR metadata, reviews, comments via plugin          |
| Write or fix tests              | `@test-engineer`                  | Creates unit, integration, and Playwright E2E tests        |
| Run a security audit            | `/security-review` (bundled)      | Security review of pending changes                         |
| Plan a feature before coding    | `feature-dev:code-architect`      | Implementation blueprint via plugin                        |
| Analyze test coverage gaps      | `@test-engineer`                  | Auto-detects Django/Jest/Vitest, finds coverage gaps       |
| Create a good commit message    | `/ccc-commit`                     | Analyzes staged changes, follows conventions               |
| Create a pull request           | `/ccc-pr`                         | Auto-generates PR description from commits                 |
| Check what I've been doing      | `/ccc-standup`                    | Summarizes last 24h across Git, GitHub, and Jira           |
| Weekly summary for manager      | `/ccc-eow-review`                 | Full week review across all sources                        |
| Prepare for backlog refinement  | `/ccc-refinement`                 | Technical analysis of tickets with code context            |
| Debug CI/CD failures            | `@ci-debugger`                    | Investigates pipeline failures, flaky tests                |
| Optimize slow queries/endpoints | `@performance-engineer`           | Profiling, bottleneck analysis, optimization               |
| Plan a database migration       | `@database-architect`             | Zero-downtime and expand-contract migration strategies     |
| Review dependencies             | `@dependency-manager`             | Auto-detects npm/pip/uv/poetry/go/cargo; audits & upgrades |
| Write documentation             | `@documentation-writer`           | README, API docs, ADRs, onboarding guides                  |
| Headless review (no session)    | `review-changes.sh`               | Runs in CI or as a shell alias                             |
| Record an architecture decision | `/ccc-adr`                        | Nygard-format ADR capturing context and consequences       |
| Ship an urgent production fix   | `/ccc-hotfix`                     | Minimal-fix branch with targeted tests and PR              |
| Capture a follow-up for later   | `/ccc-later`                      | Files a backlog item under Learn/Do/Research/Read          |
| Log a quick status update       | `/ccc-status`                     | Appends the note to today's daily log                      |
| Find what my config costs me    | `/ccc-usage-review`               | Measures 30 days of sessions, ranks proposed changes       |
| Get those changes as PRs        | `.claude/usage-review` marker     | Opts a repo in to PRs ([how](docs/usage-review.md))        |
| Style an MkDocs site            | `/ccc-mkdocs-style`               | Installs the shared Ink & Indigo Material layer            |
| Install this config in a repo   | `ccc-project-setup` (auto)        | Setup scripts, tooling vendoring, new-repo runbook         |
| Design or review a REST API     | `ccc-api-design` (auto)           | Endpoint, serializer, pagination, error-format conventions |
| Work on Django code             | `ccc-django-patterns` (auto)      | Model, view, migration, and queryset conventions           |
| Write Dockerfiles or compose    | `ccc-docker-patterns` (auto)      | Build-context, caching, and container security patterns    |
| Untangle a git mess             | `ccc-git-workflow` (auto)         | Rebase, cherry-pick, bisect, and reflog recovery           |
| Edit Terraform, K8s, or Helm    | `ccc-infrastructure` (auto)       | IaC modules, manifests, deployment configuration           |
| Write security-sensitive code   | `ccc-security-patterns` (auto)    | Auth, validation, secrets, JWT/CSRF/CORS patterns          |
| Follow the repo's test idioms   | `ccc-testing-patterns` (auto)     | Fixtures, factories, mocks, and coverage conventions       |

</details>

### Common workflows

| Goal                | Sequence                                                                                                                |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| Implement a feature | `feature-dev:code-architect` → write the code → `@test-engineer` → `/review` → `/ccc-commit` → `/ccc-pr`                |
| Fix a bug           | `@bug-resolver` → apply the fix → `/review` → `/ccc-commit`                                                             |
| Daily cycle         | `/ccc-standup` → work → `/review` → `/ccc-commit` → `/ccc-pr`                                                           |
| Review a PR         | `pr-review-toolkit:review-pr`, or `/ultrareview` (multi-agent cloud review, billed), or `review-pr.sh 142` (no session) |
| End-of-week report  | `/ccc-standup` daily → `/ccc-eow-review` for the week; `daily-report.sh` generates the daily summary headlessly         |

### Choosing a depth

Some tools overlap on purpose, from lightest to heaviest:

| Job         | Lightest → heaviest                                                                                                                                                  |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Code review | `/review` (uncommitted diff) → `feature-dev:code-reviewer` (inline, filtered) → `pr-review-toolkit:code-reviewer` (pre-merge audit) → `/ultrareview` (cloud, billed) |
| Reporting   | `daily-report.sh` (headless) → `/ccc-standup` (last 24h) → `/ccc-eow-review` (full week)                                                                             |

---

## Per-project setup

`setup-project.sh` gives one project a permission set built from stack templates, so Claude stops asking for the commands that stack runs all day. It works with either install path, and it needs the local clone — plugin users run only the `git clone` line from [Path B](#path-b--global-mode).

```mermaid
flowchart LR
  b["base.json<br/>(always included)"] --> m
  d["django.json"] --> m
  r["react.json"] --> m
  m{{"merge-settings.py<br/>a deny always beats an allow"}} --> s[".claude/settings.local.json"]
  mb["mcp-templates:<br/>base + django"] --> mm{{"merge-mcp.py"}} --> j[".mcp.json"]
```

> [!NOTE]
> Run it from **your project's** root; it refuses to run inside `claude-code-config` itself. **Nothing of the project's is deleted:** a real `.claude/agents`, `skills`, or `rules` folder is the project's own, so it stays where it is and is not linked, and a `settings.local.json` or `.mcp.json` that regenerating would change is moved beside the original as `<name>.backup.<timestamp>`.

**1. Preview** — this changes nothing:

```bash
cd ~/my-project
~/claude-code-config/scripts/setup-project.sh --list             # available stacks
~/claude-code-config/scripts/setup-project.sh --dry-run python   # what would be written
```

**2. Apply.** Name every stack the project uses; `base` is always included.

```bash
~/claude-code-config/scripts/setup-project.sh python          # one stack
~/claude-code-config/scripts/setup-project.sh django react    # several, merged
```

**3. Verify.**

```bash
~/claude-code-config/scripts/setup-project.sh --check python
```

A healthy project ends with `All checks passed!`. Run the same command later to detect drift, and re-run step 2 to fix it. `--status` shows what a project currently has.

**4. Tell git what is personal.** Add the symlinks to the project's `.gitignore`, leaving out any folder the project keeps for itself:

```gitignore
# Claude Code symlinks (personal config)
.claude/agents
.claude/skills
.claude/rules
.claude/*.backup.*
```

**Do commit** `.claude/settings.local.json` if you want the team to share the permission set.

> **Tip — alias it.** Add `alias claude-setup='~/claude-code-config/scripts/setup-project.sh'` to your shell profile, then run `claude-setup django react`.

**With the plugin enabled**, the script detects it (through `claude plugin list`) and links only `rules`, which a plugin cannot ship. The plugin already provides the agents and skills, so linking them too would list each one twice; links left by an earlier run are removed. If the script cannot ask (for example `claude` is not on your `PATH`), it says so and links all of them.

### Project tooling (`--tooling`)

The Claude layer is symlinked so updates propagate. A project's **hard tooling** — a `make check` quality gate, validators, git hooks, CI workflows, a Claude-on-web bootstrap — can't be symlinked (GitHub Actions only runs workflows physically present in the repo). So `--tooling` **copies** that layer in. Existing files are never overwritten, and a project lists any payload file it has deliberately dropped in `.tooling-ignore` (one destination-relative path per line) so a later run leaves it alone.

```bash
setup-project.sh python --tooling               # Claude layer + tooling layer
setup-project.sh --tooling                      # tooling layer only
setup-project.sh python --tooling --git-hooks   # ...and activate the copied git hooks
```

`--git-hooks` sets a repo-local `core.hooksPath`, which **shadows** any global git-hooks dispatcher you already run, so it is opt-in.

<details>
<summary><strong>What gets copied into the project root</strong></summary>

| Path                                                      | What it is                                                                                                                                                                                                                       |
| --------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Makefile`                                                | `make check` aggregate gate: link + anchor validators plus a `stack-check` target you wire to your lint/test                                                                                                                     |
| `scripts/`                                                | `check-links.sh`, `check_anchors.py`, `check-commit-msg.sh`, and the stale-branch trio (`check-stale-branches.sh`, `sweep-stale-branches.sh`, `_lib-stale-branches.sh`)                                                          |
| `.githooks/`                                              | `pre-commit` (runs `make check`) and `commit-msg` (Conventional Commits), activated via `core.hooksPath`                                                                                                                         |
| `.github/workflows/`                                      | `check.yml` (gate on PR + push), `commit-style.yml` (PR-title lint), `scheduled-check.yml` (weekly drift cron)                                                                                                                   |
| `.editorconfig`, `.markdownlint-cli2.jsonc`               | Editor and markdown-lint defaults                                                                                                                                                                                                |
| `.claude/hooks/session-start.sh`, `.claude/settings.json` | **Claude-on-web bootstrap** — a `SessionStart` hook that stack-detects and installs deps when `CLAUDE_CODE_REMOTE=true` (a no-op locally), plus the committed settings that wire it. Commit both; keep them out of `.gitignore`. |

The payload lives in [`tooling/`](tooling/); [`scripts/install-tooling.sh`](scripts/install-tooling.sh) performs the copy. After install, wire your stack's lint/test into the Makefile's `stack-check` target — the installer prints a suggested snippet for your project type.

</details>

---

## Customizing

**Clone** to use the config as-is or contribute back; **fork** to shape the agents and skills to your own workflow. A fork still pulls upstream updates:

```bash
git remote add upstream https://github.com/edjchapman/claude-code-config.git
git fetch upstream && git merge upstream/main
```

**Adding an agent** — create `agents/my-agent.md`:

```yaml
---
name: my-agent
description: Brief description for when Claude should use this agent
model: opus
---
## Instructions

Your detailed agent instructions here...
```

**Adding a skill, hook, or template** — the canonical recipes, each with an exemplar to copy, are in the **Self-Extension Guide** in [`docs/extending.md`](docs/extending.md). In short:

- Domain-knowledge skill → `skills/<name>/SKILL.md` with `description: "<what>. Use when <trigger>."` (loaded by description)
- User-only workflow skill → same layout, plus `disable-model-invocation: true` (+ optional `argument-hint:`)
- Permission template → `settings-templates/<stack>.json` (`_source`, `_version`, `permissions.allow/deny`), then `setup-project.sh <stack>`
- Hook → edit `hooks/hooks.json` only; `settings.json`'s `hooks` block is generated from it

**Personal settings** go straight into `~/.claude/settings.json`. Keys the repo does not manage (`model`, `permissions`, account-gated plugins) survive every sync.

<details>
<summary><strong>Repository layout</strong></summary>

<!-- BEGIN GENERATED: repo-tree -->

<!-- prettier-ignore-start -->

```
claude-code-config/
├── agents/                  # Agent definitions (markdown)
├── skills/                  # Domain + workflow skills (skills/<name>/SKILL.md)
├── rules/                   # Path-scoped code style rules (markdown)
├── output-styles/           # Output styles (markdown)
├── settings-templates/      # Permission templates (JSON)
├── mcp-templates/           # MCP server templates (JSON)
├── hooks/
│   └── hooks.json           # Hook definitions — source of truth (ADR-0001)
├── settings.json            # Plugin config; 'hooks' key generated from hooks/hooks.json
├── tooling/                 # Vendored project hard-tooling payload (--tooling)
└── scripts/
    ├── setup-global.sh      # One-time machine setup
    ├── setup-project.sh     # Per-project setup (+ --tooling)
    ├── install-tooling.sh   # Vendors tooling/ into a project (--tooling)
    ├── install-mkdocs-style.sh  # Installs/updates the shared MkDocs style layer
    ├── merge-settings.py    # Permission template merger
    ├── merge-mcp.py         # MCP template merger
    ├── sync-global-settings.py  # Mirrors settings.json into ~/.claude (ADR-0002)
    ├── generate.py          # Regenerates generated regions (ADR-0001)
    ├── check-context-budget.py  # pre-commit+CI: always-loaded context ≤ byte budget
    ├── check-agent-frontmatter.py  # pre-commit+CI: agent frontmatter contract
    ├── check-settings-keys.py  # pre-commit+CI: settings.json keys allowlisted
    ├── check-plugin-drift.py  # pre-commit, local only: marketplace clone at the locked commit
    ├── check-attribution.py  # CI: no Claude attribution in a PR's commits or body
    ├── lib/                 # Shared Python helpers (primitives, catalog renderers)
    ├── hooks/               # Hook scripts (annotated with their trigger)
    │   ├── dangerous-cmd-check.sh      # PreToolUse (Bash), PreSkillShellCommand (Bash)
    │   ├── format-on-edit.sh           # PostToolUse (Write|Edit)
    │   ├── iterm2-status.sh            # SessionStart, PostToolUse, PreToolUse, Notification, SessionEnd, UserPromptSubmit, PermissionRequest, Stop, StopFailure, SubagentStop
    │   ├── log-tool-failure.sh         # PostToolUseFailure
    │   ├── notify-attention.sh         # Notification
    │   ├── post-compact-restore.sh     # PostCompact
    │   ├── pre-compact-state.sh        # PreCompact
    │   ├── session-end.sh              # SessionEnd
    │   ├── settings-drift-check.sh     # SessionStart
    │   ├── shell-file-access-nudge.sh  # PreToolUse (Bash|Monitor)
    │   ├── statusline.sh               # settings.json statusLine.command
    │   ├── stop-check.sh               # Stop
    │   ├── usage-review-reminder.sh    # SessionStart (startup)
    │   └── lib/                        # shared helpers sourced by the hook scripts
    └── cli/                 # Headless CLI automation scripts
        ├── daily-report.sh
        ├── explain-error.sh
        ├── review-changes.sh
        └── review-pr.sh
```

<!-- prettier-ignore-end -->
<!-- END GENERATED: repo-tree -->

</details>

---

## Update and uninstall

### Update

| Installed as | Run                                                                                                                      |
| ------------ | ------------------------------------------------------------------------------------------------------------------------ |
| Plugin       | `claude plugin marketplace update claude-code-config`, then `claude plugin update claude-code-config@claude-code-config` |
| Global mode  | `git -C ~/claude-code-config pull`, then `~/claude-code-config/scripts/setup-global.sh` to apply settings changes        |
| Each project | `setup-project.sh --check <stacks>`, then re-run without `--check` if it reports drift                                   |

### Uninstall

**Plugin:**

```bash
claude plugin uninstall claude-code-config@claude-code-config
claude plugin marketplace remove claude-code-config
```

**Global mode** — these remove symlinks only; the clone and your own files are untouched:

```bash
# ~/.claude/commands only exists on older installs
rm -f ~/.claude/agents ~/.claude/skills ~/.claude/rules ~/.claude/output-styles ~/.claude/CLAUDE.md ~/.claude/commands
```

- **Anything the setup moved aside** is still in `~/.claude/` as `<name>.backup.<timestamp>` (your old `CLAUDE.md`, or a folder of your own agents or skills) — rename it back.
- **`~/.claude/settings.json` is a real file** holding your personal keys beside the mirrored ones, so do not delete it wholesale. Restore the `settings.json.before-ccc` copy from the quick start, or edit out the keys you no longer want.

**A project:**

```bash
# .claude/commands only exists on older installs
rm -f .claude/agents .claude/skills .claude/rules .claude/commands
rm .claude/settings.local.json   # optionally, the generated permissions too
```

**Moved the clone?** Re-run `setup-global.sh`, then `setup-project.sh` in each project, from the new location to refresh the symlinks.

---

## Troubleshooting

| Symptom                                                                          | Cause                                                             | Fix                                                                                |
| -------------------------------------------------------------------------------- | ----------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `Error: python3 not found in PATH` or `Python 3.8+ required`                     | Python is missing or too old                                      | macOS: `brew install python@3.11`. Ubuntu: `sudo apt install python3`              |
| Agents and skills vanished after moving or renaming the clone                    | The symlinks still point at the old path                          | Re-run `setup-global.sh`, and `setup-project.sh` in each project                   |
| A session-start warning says `settings.json` has drifted                         | The repo's settings changed since the last sync                   | Re-run `setup-global.sh`                                                           |
| Hooks fail with "No such file or directory"                                      | The clone path contains a space, or `~/.claude/agents` is missing | Move the clone to a path without spaces and re-run `setup-global.sh`               |
| The formatting hook does nothing                                                 | A hook only runs when its tool is installed                       | Install `ruff` (Python) or `prettier` (JS, TS, Markdown)                           |
| `Error: Unknown template 'x'`                                                    | No stack by that name                                             | `setup-project.sh --list`                                                          |
| `Error: this is the claude-code-config repo itself, not a project`               | `setup-project.sh` was run from inside the clone                  | `cd` to your project's root and run it again                                       |
| `--check` says agents and skills are "provided by the claude-code-config plugin" | The plugin is enabled, so the project links only `rules`          | Nothing — this is the intended state                                               |
| `claude plugin install` finds a different `claude-code-config`                   | Another marketplace you added defines a plugin with the same name | Use the scoped form `claude-code-config@claude-code-config` (`plugin@marketplace`) |

Still stuck? [Open an issue](https://github.com/edjchapman/claude-code-config/issues) with the command you ran and its full output.

---

## Docs and project

| Read                                           | For                                                                         |
| ---------------------------------------------- | --------------------------------------------------------------------------- |
| [`docs/architecture.md`](docs/architecture.md) | Full reference: scripts, hook formats, settings keys, templates, automation |
| [`docs/extending.md`](docs/extending.md)       | Skill vs agent, plugin vs custom, copy-an-exemplar recipes                  |
| [`docs/usage-review.md`](docs/usage-review.md) | Letting `/ccc-usage-review` open pull requests                              |
| [`docs/adr/`](docs/adr/)                       | Why things are the way they are (Architecture Decision Records)             |
| [`CONTEXT.md`](CONTEXT.md)                     | Glossary of the terms used across this repo                                 |

[Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md) · [Changelog](CHANGELOG.md) · [License](LICENSE)

PRs welcome. Licensed under **MIT** — see [LICENSE](LICENSE).
