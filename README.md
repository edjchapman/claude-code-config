<div align="center">

# Claude Code Config

[![Validate Config](https://github.com/edjchapman/claude-code-config/actions/workflows/validate-config.yml/badge.svg)](https://github.com/edjchapman/claude-code-config/actions/workflows/validate-config.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-config-d97757.svg)](https://claude.ai/code)

**A single source of truth for [Claude Code](https://claude.ai/code) — reusable agents, skills, hooks, and permission templates that propagate to every project and machine.**

<!-- BEGIN GENERATED: counts -->

<!-- prettier-ignore-start -->

`8 specialist agents` · `19 skills` · `14 permission templates` · `7 MCP templates` · `22 lifecycle hooks` · `3 style rules` · `1 output style` · `4 CLI scripts`

<!-- prettier-ignore-end -->
<!-- END GENERATED: counts -->

[**📖 Case study →**](https://edwardchapman.co.uk/projects/claude-code-config)

<br/>

![Composing Django + React permissions into one project with a single command](docs/demo.gif)

<sub><code>setup-project.sh --dry-run django react</code> — two stacks compose into one merged, deny-aware permission set.</sub>

</div>

---

## Contents

- [🤔 Why This Exists](#-why-this-exists)
- [🚀 Quick Start](#-quick-start)
- [🧰 What's Inside](#-whats-inside)
- [🧭 Choosing & Composing](#-choosing--composing)
- [🔧 How Setup Works](#-how-setup-works)
- [🎨 Customization](#-customization)
- [❓ Troubleshooting](#-troubleshooting)
- [📋 Requirements](#-requirements)
- [📚 Project & Docs](#-project--docs)

---

## 🤔 Why This Exists

Claude Code stores configuration in `~/.claude/` (global) and `.claude/` (per-project). Keeping that consistent across projects and machines is tedious — agents get copied around, commands are duplicated, permission templates drift, and every new machine means manual setup.

This repo fixes that with **one canonical config** that everything else links back to:

- **Symlinks** (agents, skills, rules) so updates propagate everywhere automatically, plus a **mirrored** `settings.json` that a sync keeps fresh ([ADR-0002](docs/adr/0002-mirror-settings-json-instead-of-symlinking.md))
- **Composable templates** for different project types
- **Hooks** for auto-formatting, safety checks, and notifications
- **Skills & rules** for passive domain knowledge and style judgement
- **Setup scripts** that work on any machine

```mermaid
flowchart LR
  repo["claude-code-config<br/>(one canonical repo)"]
  subgraph Global["~/.claude — global"]
    direction TB
    a["agents · skills · rules"]
    set["settings.json<br/>(mirrored real file)"]
  end
  subgraph Proj[".claude — per-project"]
    direction TB
    sl["settings.local.json"]
    mcp[".mcp.json"]
  end
  repo -- "setup-global.sh<br/>(symlink)" --> a
  repo -- "sync-global-settings.py<br/>(mirror — ADR-0002)" --> set
  repo -- "setup-project.sh<br/>(merge templates)" --> Proj
```

One repo links into every machine and composes per-project permissions (template merge). Symlinked directories propagate a change here live; the mirrored `settings.json` applies it on the next sync ([ADR-0002](docs/adr/0002-mirror-settings-json-instead-of-symlinking.md)) — either way, nothing is copied around by hand.

---

## 🚀 Quick Start

There are two ways to consume this repo: as a **plugin** (recommended) or in **global mode** (legacy, still supported). Both modes coexist — hook paths use `${CLAUDE_PLUGIN_ROOT:-<readlink fallback>}`, so they resolve either way.

### Option A — Plugin install (recommended)

```bash
# From inside Claude Code:
/plugin marketplace add edjchapman/claude-code-config
/plugin install claude-code-config
```

> **How the name resolves:** there is no global plugin registry — `/plugin install` looks the name up only in marketplaces you have added, so after the `marketplace add` above it can only install from this repo. In the unlikely case another added marketplace also defines a `claude-code-config` plugin, use the scoped form: `/plugin install claude-code-config@claude-code-config` (`plugin@marketplace`).

Then add per-project permissions only:

```bash
cd ~/my-django-project
~/Development/claude-code-config/scripts/setup-project.sh django   # settings.local.json + .mcp.json
```

### Option B — Global mode (legacy)

```bash
# 1. Clone (or fork to customize)
git clone https://github.com/edjchapman/claude-code-config.git ~/claude-code-config

# 2. Global config (symlinks + settings mirror into ~/.claude/)
~/Development/claude-code-config/scripts/setup-global.sh

# 3. Project config (from your project directory)
cd ~/my-django-project
~/Development/claude-code-config/scripts/setup-project.sh django

# 4. Start Claude Code — agents and skills are now available
claude
```

> **Tip — alias it.** Add `alias claude-setup='~/Development/claude-code-config/scripts/setup-project.sh'` to your shell profile, then run `claude-setup django react`.

### Fork or Clone?

| Approach  | When to use                                   |
| --------- | --------------------------------------------- |
| **Clone** | Use as-is, or contribute improvements back    |
| **Fork**  | Customize agents/skills for your own workflow |

Forks can still pull upstream updates:

```bash
git remote add upstream https://github.com/edjchapman/claude-code-config.git
git fetch upstream && git merge upstream/main
```

---

## 🧰 What's Inside

Everything falls into two modes — tools you **invoke** and tools that **auto-activate**:

|             | Active (you invoke)                               | Passive (auto-activates)                                                     |
| ----------- | ------------------------------------------------- | ---------------------------------------------------------------------------- |
| **What**    | Specialist agents, workflow skills, CLI scripts   | Domain skills, rules, hooks                                                  |
| **How**     | `@name`, `/name`, or shell command                | Skills load by description; rules/hooks by file patterns or lifecycle events |
| **Example** | `@bug-resolver`, `/ccc-commit`, `daily-report.sh` | `ccc-testing-patterns` loads when you write tests                            |

> Some capabilities are now handled by **bundled plugins** rather than custom artifacts: `/review` + `pr-review-toolkit:review-pr` (code review), `feature-dev:code-architect` (implementation blueprints), `/security-review` (security audits).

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

Invoke with `/<name>`. Custom commands were merged into skills upstream, so these live in `skills/<name>/SKILL.md` alongside the domain skills (this repo's former `commands/` directory was migrated accordingly). Skills with a "Use when…" clause can also be auto-invoked by Claude from plain English (e.g. "commit my staged work" → `/ccc-commit`); user-only ones set `disable-model-invocation: true`. `/ccc-standup` and `/ccc-eow-review` can additionally be fired by a scheduled routine.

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

Domain knowledge Claude loads automatically based on the conversation — matched from each skill's `description:`, no explicit invocation needed. Skills use the nested layout `skills/<name>/SKILL.md`.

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

Path-scoped style judgement (`paths` frontmatter). Skills carry patterns, loaded on relevance; rules carry style judgement, loaded on file match. Neither enforces — enforcement is a hook or a linter, so a rule holds only what a linter cannot say.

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

Run automatically at lifecycle events. Defined in `hooks/hooks.json` — the source of truth ([ADR-0001](docs/adr/0001-hooks-json-is-the-source-of-truth.md)), spliced into `settings.json` for the global install mode. Scripts live in `scripts/hooks/` and only run when their tools are present (e.g. `ruff`, `prettier`).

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

Composable permission sets merged into `settings.local.json`. `base` is always included; `deny` beats `allow` during merge.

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

```bash
setup-project.sh python          # Python project
setup-project.sh django react    # Full-stack (combine multiple)
setup-project.sh all             # ALL templates combined
```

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
alias cr='~/Development/claude-code-config/scripts/cli/review-changes.sh'
alias cpr='~/Development/claude-code-config/scripts/cli/review-pr.sh'
alias cdr='~/Development/claude-code-config/scripts/cli/daily-report.sh'
alias cee='~/Development/claude-code-config/scripts/cli/explain-error.sh'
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

Sandbox mode constrains Bash execution. It ships **disabled** so the baseline config doesn't change a user's security posture when symlinked into projects:

```json
"sandbox": { "enabled": false, "autoAllowBashIfSandboxed": false }
```

Opt in via local/per-project settings once you've confirmed the boundary is acceptable. `autoAllowBashIfSandboxed` reduces prompts inside sandboxed worktrees — enable deliberately; silent auto-approved Bash is exactly what shared configs should avoid.

</details>

---

## 🧭 Choosing & Composing

### "I want to…" lookup

<details>
<summary><strong>Task → tool cheat sheet</strong> — click to expand</summary>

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

### Tool depth layers

Some tools overlap intentionally at different depths:

```
Code review:     /review  →  feature-dev:code-reviewer  →  pr-review-toolkit:code-reviewer  →  /ultrareview
                 (uncommitted)  (inline, filtered)         (pre-merge audit)                   (multi-agent cloud)

Reporting:       daily-report.sh  →  /ccc-standup  →  /ccc-eow-review
                 (headless)          (24h)            (full week)
```

### Common workflows

<details>
<summary><strong>Implement a feature</strong></summary>

```
feature-dev:code-architect    # 1. Implementation blueprint (plugin)
  (you write the code)         # 2. Implement
@test-engineer                 # 3. Write tests
/review                        # 4. Quick diff check
/ccc-commit → /ccc-pr          # 5. Ship it
```

</details>

<details>
<summary><strong>Fix a bug</strong></summary>

```
@bug-resolver                  # Investigate root cause
  (you fix the code)           # Apply the fix
/review → /ccc-commit          # Quick check and commit
```

</details>

<details>
<summary><strong>Daily development cycle</strong></summary>

```
/ccc-standup                   # Generate standup notes
  (you work)                   # Write code
/review                        # Quick diff check before committing
/ccc-commit → /ccc-pr          # Commit and open PR
```

</details>

<details>
<summary><strong>Review a PR</strong></summary>

```
pr-review-toolkit:review-pr    # Bundled plugin: full PR analysis
/ultrareview                   # ...or deeper: multi-agent cloud review (billed)
review-pr.sh 142               # ...or headless: no interactive session
```

</details>

<details>
<summary><strong>End-of-week reporting</strong></summary>

```
/ccc-standup                   # Daily: last 24h activity
/ccc-eow-review                # Weekly: full week across Git, GitHub, and Jira
daily-report.sh                # Headless: auto-generate daily summary
```

</details>

---

## 🔧 How Setup Works

### What gets created

**Global** (`setup-global.sh`) — in `~/.claude/`:

```
~/.claude/
├── agents          -> claude-code-config/agents
├── skills          -> claude-code-config/skills
├── rules           -> claude-code-config/rules
└── settings.json      # real file, mirrored from claude-code-config/settings.json
```

**Project** (`setup-project.sh`) — in your project:

```
your-project/
├── .mcp.json                  # MCP server config (if applicable)
└── .claude/
    ├── agents              -> claude-code-config/agents
    ├── skills              -> claude-code-config/skills
    ├── rules               -> claude-code-config/rules
    └── settings.local.json    # generated from templates
```

### Settings files

- **`settings.json`** (global): plugin enablement, hooks, status line, output style — applies everywhere via a mirrored copy in `~/.claude/settings.json`, kept fresh by `scripts/sync-global-settings.py` (deliberately **not** a symlink, so runtime settings writes never land in this repo — [ADR-0002](docs/adr/0002-mirror-settings-json-instead-of-symlinking.md)). Keys the repo doesn't manage (`model`, `permissions`, personal plugin entries) are yours and survive every sync. It deliberately pins **no** `model` (consumers get their account default; see [`docs/architecture.md`](docs/architecture.md)). `setup-project.sh` does **not** create a per-project copy. A project may still commit its own `.claude/settings.json` for environment-specific hooks (e.g. the Claude-on-web bootstrap from `--tooling`); Claude layers project settings over global.
- **`settings.local.json`** (generated): permissions — which bash commands and tools Claude can use in your project.

### Project tooling (`--tooling`)

The Claude layer is symlinked so updates propagate. A project's **hard tooling** — a `make check` quality gate, validators, git hooks, CI workflows, a Claude-on-web bootstrap — can't be symlinked (GitHub Actions only runs workflows physically present in the repo). So `setup-project.sh <type> --tooling` **copies** (vendors) that layer in idempotently — existing files are never clobbered. A project that has deliberately dropped or replaced a payload file lists it in `.tooling-ignore` at its root, one destination-relative path per line, so a later run reports it as ignored instead of silently restoring it.

```bash
setup-project.sh python --tooling    # Claude layer + tooling layer
setup-project.sh --tooling           # tooling layer only
scripts/install-tooling.sh --hooks   # ...equivalently, the helper directly
```

<details>
<summary><strong>What gets vendored into the project root</strong></summary>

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

### Directory structure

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
    │   ├── check-duplicates.sh         # pre-commit + CI (not a runtime hook)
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

### Keeping settings in sync

```bash
cd ~/my-project
setup-project.sh --check django   # Check drift + symlinks
setup-project.sh django           # Regenerate if drifted
```

---

## 🎨 Customization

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

**Adding a skill or template** — the canonical recipes (with exemplar pointers) live in the **Self-Extension Guide** in [`docs/extending.md`](docs/extending.md). In short:

- Domain-knowledge skill → `skills/<name>/SKILL.md` with `description: "<what>. Use when <trigger>."` (loaded by description)
- User-only workflow skill → same layout, plus `disable-model-invocation: true` (+ optional `argument-hint:`)
- Permission template → `settings-templates/<stack>.json` (`_source`, `_version`, `permissions.allow/deny`), then `setup-project.sh <stack>`

### Git setup for projects

Add the personal symlinks to your project's `.gitignore`:

```gitignore
# Claude Code symlinks (personal config)
.claude/agents
.claude/skills
.claude/rules
.claude/settings.json
```

**Do commit** `settings.local.json` if you want to share permissions with your team — the symlinks are personal, but the permission set is worth sharing.

### Uninstalling / cleanup

<details>
<summary><strong>Remove symlinks / move the repo</strong></summary>

```bash
# Remove global symlinks (~/.claude/commands only exists on older installs)
rm -f ~/.claude/agents ~/.claude/commands ~/.claude/skills ~/.claude/rules

# ~/.claude/settings.json is a real file, NOT a symlink (ADR-0002): it holds your
# personal keys (model pin, permissions) alongside the mirrored repo keys, so
# don't delete it wholesale — edit out the managed keys if you want them gone.

# Remove from a project (.claude/commands only exists on older installs)
rm -rf .claude/agents .claude/commands .claude/skills .claude/rules .claude/settings.json
rm .claude/settings.local.json   # optionally, generated permissions too

# After moving the repo, re-run setups to refresh symlinks
~/new-location/claude-code-config/scripts/setup-global.sh
cd ~/my-project && ~/new-location/claude-code-config/scripts/setup-project.sh django
```

</details>

---

## ❓ Troubleshooting

<details>
<summary><strong>Common issues</strong></summary>

**Python not found**

```bash
python3 --version  # Need 3.8+
# macOS: brew install python@3.11   |   Ubuntu: sudo apt install python3
```

**Symlinks broken after moving the repo** — re-run both setups:

```bash
~/Development/claude-code-config/scripts/setup-global.sh
cd ~/my-project && ~/Development/claude-code-config/scripts/setup-project.sh django
```

**"Circular symlink" error** — you're running `setup-project.sh` from inside the config repo. Run it from your actual project directory instead.

</details>

---

## 📋 Requirements

- Bash shell (macOS, Linux, or WSL on Windows)
- Python 3.8+
- [Claude Code CLI](https://claude.ai/code)

**Windows:** these scripts need a Unix-like environment. Use [WSL](https://docs.microsoft.com/en-us/windows/wsl/install) (recommended) and run scripts from within it; Git Bash may work but is untested. Note that symlinks created in WSL aren't visible to native Windows apps.

---

## 📚 Project & Docs

[Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md) · [Changelog](CHANGELOG.md) · [License](LICENSE)

PRs welcome. Licensed under **MIT** — see [LICENSE](LICENSE).
