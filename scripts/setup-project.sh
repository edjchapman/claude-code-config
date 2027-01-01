#!/usr/bin/env bash
# Setup project-level Claude Code configuration
#
# Usage:
#   ./setup-project.sh <type> [type2] ...   # Set up project with templates
#   ./setup-project.sh all                  # Set up with ALL templates
#   ./setup-project.sh --list               # Show available templates
#   ./setup-project.sh --check <types>      # Check for settings drift and symlinks
#   ./setup-project.sh --status             # Show current configuration state
#   ./setup-project.sh --dry-run <types>    # Preview changes without applying
#   ./setup-project.sh <types> --tooling    # Also vendor the tooling layer
#   ./setup-project.sh <types> --tooling --git-hooks
#                                           # ...and activate the vendored git
#                                           # hooks (sets a repo-local
#                                           # core.hooksPath, which SHADOWS any
#                                           # global git-hooks dispatcher)
#   ./setup-project.sh --help               # Show this help
#
# Examples:
#   ./setup-project.sh python               # Python project
#   ./setup-project.sh django react         # Full-stack Django + React
#   ./setup-project.sh all                  # All templates (full permissions)
#   ./setup-project.sh --check django       # Verify settings match templates
#   ./setup-project.sh --dry-run django     # Preview what would be created
#
# This script creates a .claude/ directory in your current project with:
#   - Symlinks to shared agents, skills, and rules (rules only when this
#     repo's plugin is enabled: the plugin already provides the other two).
#     A real directory of the project's own stays, and is not linked.
#   - Generated settings.local.json from merged templates
#
# It never deletes a project's own work: a settings.local.json or .mcp.json that
# regenerating would change is moved to <name>.backup.<timestamp>. It refuses to
# install into this repo itself.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
TEMPLATES_PATH="$REPO_ROOT/settings-templates"
MCP_TEMPLATES_PATH="$REPO_ROOT/mcp-templates"
DRY_RUN=false

# Extract the --tooling / --git-hooks modifiers (they can appear anywhere
# alongside the project types). Neither is a template: --tooling triggers
# vendoring the tooling layer (Makefile + validator scripts + CI workflows +
# git hooks) via scripts/install-tooling.sh after the Claude-layer setup, and
# --git-hooks additionally activates the vendored hooks by setting a repo-local
# core.hooksPath. Strip both from the positional args here so the flag handlers
# below never see them.
#
# --git-hooks is opt-in because a repo-local core.hooksPath SHADOWS a global
# git-hooks dispatcher (e.g. ~/.config/git/hooks running a secret scan), which
# silently drops those checks on every commit. Invariant: a project's hook
# mechanism must not silently shadow a global one. Vendoring the payload is
# safe; activating it is the part that needs a deliberate choice.
INSTALL_TOOLING=false
WIRE_GIT_HOOKS=false
_args=()
for _a in "$@"; do
  case "$_a" in
    --tooling) INSTALL_TOOLING=true ;;
    --git-hooks) WIRE_GIT_HOOKS=true ;;
    *) _args+=("$_a") ;;
  esac
done
set -- "${_args[@]}"

_tooling_hook_flag() {
  [ "$WIRE_GIT_HOOKS" = true ] && printf '%s' "--hooks"
}

# `--tooling` with no project type → install only the tooling layer.
if [ "$INSTALL_TOOLING" = true ] && [ $# -eq 0 ]; then
  echo "Installing project tooling only (no Claude-layer templates)..."
  # shellcheck disable=SC2046 # deliberate word-split: empty unless --git-hooks
  exec "$SCRIPT_DIR/install-tooling.sh" $(_tooling_hook_flag)
fi

# Check Python 3.8+ is available
check_python() {
  if ! command -v python3 &> /dev/null; then
    echo "Error: python3 not found in PATH"
    echo "Please install Python 3.8 or later"
    exit 1
  fi

  PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
  PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
  PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)

  if [ "$PYTHON_MAJOR" -lt 3 ] || { [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 8 ]; }; then
    echo "Error: Python 3.8+ required, but found Python $PYTHON_VERSION"
    exit 1
  fi
}

# mcp_types_for <type>... — sets MCP_TYPES to "base" plus each requested type
# that has an MCP template, and HAS_MCP to whether any of them did.
# Permission templates and MCP templates are separate sets (`docker` has
# permissions but no MCP template), and merge-mcp.py fails on a type with no
# template, so every mode that merges MCP config filters through here.
mcp_types_for() {
  MCP_TYPES=("base")
  HAS_MCP=false
  local requested
  for requested in "$@"; do
    if [ -f "$MCP_TEMPLATES_PATH/$requested.json" ]; then
      MCP_TYPES+=("$requested")
      HAS_MCP=true
    fi
  done
}

# The primitives a project gets by symlink, the ones an enabled plugin already
# delivers, and the ones the project keeps a directory of its own for.
# resolve_links settles all three for the run.
LINK_ITEMS=(agents skills rules)
PLUGIN_ITEMS=()
OWN_ITEMS=()

# Whether Claude Code reports this repo's plugin enabled: yes, no, or unknown
# when it could not be asked. resolve_links sets it.
PLUGIN_STATE=no

# plugin_enabled — exit 0 when Claude Code reports this repo's plugin enabled,
# at user scope or for the current directory; 1 when it reports otherwise; 2
# when it could not be asked (no `claude`, no python3, output that does not
# parse).
plugin_enabled() {
  command -v claude &> /dev/null && command -v python3 &> /dev/null || return 2
  claude plugin list --json 2> /dev/null \
    | python3 -c '
import json, os, sys

try:
    name = json.load(open(sys.argv[1]))["name"]
    here = os.path.realpath(sys.argv[2])
    for entry in json.load(sys.stdin):
        path = entry.get("projectPath")
        if (
            entry.get("enabled") is True
            and str(entry.get("id", "")).split("@")[0] == name
            and (entry.get("scope") == "user" or (path and os.path.realpath(path) == here))
        ):
            sys.exit(0)
except Exception:
    sys.exit(2)
sys.exit(1)
' "$REPO_ROOT/.claude-plugin/plugin.json" "$(pwd)"
}

# With the plugin enabled, agents and skills already reach the project through
# it, and linking them as well lists every one twice. Rules always link: a
# plugin cannot ship them. An unknown state links everything, as the script
# did before it could detect the plugin.
#
# A real directory is the project's own and often tracked in its git repo, so it
# is never swapped for a link: that shows as deleted files there, and sends
# later edits into this clone.
resolve_links() {
  local status=0 item links=()
  plugin_enabled || status=$?
  case "$status" in
    0)
      PLUGIN_STATE=yes
      LINK_ITEMS=(rules)
      PLUGIN_ITEMS=(agents skills)
      ;;
    1) PLUGIN_STATE=no ;;
    *) PLUGIN_STATE=unknown ;;
  esac
  for item in "${LINK_ITEMS[@]}"; do
    if is_own_directory "$item"; then
      OWN_ITEMS+=("$item")
    else
      links+=("$item")
    fi
  done
  LINK_ITEMS=("${links[@]}")
}

# is_own_directory <item> — .claude/<item> is a real directory in this project.
# A .claude that is itself a symlink gets replaced, so nothing seen through it
# counts.
is_own_directory() {
  [ ! -L .claude ] && [ ! -L ".claude/$1" ] && [ -d ".claude/$1" ]
}

# note_unknown_plugin — say so when the links were chosen without an answer
# from Claude Code, so a plugin user knows why agents and skills are linked.
note_unknown_plugin() {
  if [ "$PLUGIN_STATE" = unknown ]; then
    echo "Note: Could not ask Claude Code which plugins are enabled (is \`claude\` on your PATH?),"
    echo "  so agents, skills and rules are all linked. If you use the claude-code-config"
    echo "  plugin, fix that and re-run to drop the agents and skills links."
    echo ""
  fi
}

# is_setup_link <item> — .claude/<item> is a symlink this script made: it
# points into this clone, or it dangles because the clone it pointed at has
# moved. A directory, or a link that resolves elsewhere, is the project's own.
is_setup_link() {
  [ -L ".claude/$1" ] || return 1
  [ "$(readlink ".claude/$1")" = "$REPO_ROOT/$1" ] || [ ! -e ".claude/$1" ]
}

# generate_file <destination> <command...> — write <command>'s stdout to
# <destination>. Claude Code and people both edit these files, so the old copy
# is kept as <destination>.backup.<timestamp> whenever the content differs. An
# unchanged file is left alone: a routine re-run should not pile up backups.
# A failed command leaves the existing file as it was.
generate_file() {
  local dest="$1" tmp="$1.tmp.$$" backup
  shift
  "$@" > "$tmp" || {
    rm -f "$tmp"
    exit 1
  }
  if [ -f "$dest" ] && ! cmp -s "$tmp" "$dest"; then
    backup="$dest.backup.$(date +%s)"
    echo "Backing up existing file: $dest -> $backup"
    mv "$dest" "$backup"
  fi
  mv "$tmp" "$dest"
}

# in_own_repo — the current directory is this repo, or inside it.
in_own_repo() {
  local here repo
  here="$(pwd -P)"
  repo="$(cd "$REPO_ROOT" && pwd -P)"
  case "$here/" in
    "$repo"/*) return 0 ;;
  esac
  return 1
}

# Each template with the `_description` it carries, read off disk: a list
# written out by hand here fell seven templates behind the directory.
# Without python3 the names still print, so --help never fails.
print_templates() {
  if command -v python3 &> /dev/null; then
    python3 - "$TEMPLATES_PATH" << 'PY'
import json
import sys
from pathlib import Path

for path in sorted(Path(sys.argv[1]).glob("*.json")):
    try:
        description = json.loads(path.read_text()).get("_description", "")
    except (OSError, ValueError):
        description = ""
    print(f"  {path.stem:<11} {description}".rstrip())
PY
  else
    for template in "$TEMPLATES_PATH"/*.json; do
      echo "  $(basename "$template" .json)"
    done
  fi
}

# Show help
show_help() {
  echo "Setup project-level Claude Code configuration"
  echo ""
  echo "Usage:"
  echo "  $0 <type> [type2] ...      Set up project with specified templates"
  echo "  $0 all                     Set up with ALL templates"
  echo "  $0 --list, -l              Show available templates"
  echo "  $0 --check, -c <types>     Check settings drift and symlink integrity"
  echo "  $0 --status, -s            Show current configuration state"
  echo "  $0 --dry-run, -n <types>   Preview changes without applying"
  echo "  $0 <types> --tooling       Also vendor the tooling layer (Makefile,"
  echo "                             scripts, CI, git hooks) — copied, not symlinked"
  echo "  $0 <types> --tooling --git-hooks"
  echo "                             ...and activate them: sets a repo-local"
  echo "                             core.hooksPath, which SHADOWS a global"
  echo "                             git-hooks dispatcher. Opt-in for that reason;"
  echo "                             prefer invoking the vendored checks from your"
  echo "                             existing hook manager instead."
  echo "  $0 --help, -h              Show this help"
  echo ""
  echo "Available templates:"
  echo "  all         All templates below (full permissions)"
  print_templates
  echo ""
  echo "Examples:"
  echo "  $0 python               # Python project"
  echo "  $0 django               # Django project"
  echo "  $0 react                # React frontend"
  echo "  $0 django react         # Full-stack Django + React"
  echo "  $0 all                  # Everything (full permissions)"
  echo "  $0 go                   # Go project"
  echo "  $0 --check django       # Verify settings match templates"
  echo "  $0 --status             # Show what's currently configured"
  echo "  $0 --dry-run all        # Preview all templates"
  echo ""
  echo "This creates in your project:"
  echo "  .claude/"
  echo "  ├── agents              -> (symlink to repo agents)"
  echo "  ├── skills              -> (symlink to repo skills)"
  echo "  ├── rules               -> (symlink to repo rules)"
  echo "  ├── settings.local.json (merged from base + your templates - permissions)"
  echo "  └── .mcp.json           (merged from mcp-templates - MCP server config)"
  echo ""
  echo "  With the claude-code-config plugin enabled, only rules is linked: the plugin"
  echo "  already provides agents and skills, and a second copy would list each twice."
  echo ""
  echo "  Nothing of yours is deleted: a real agents, skills or rules directory stays"
  echo "  where it is and is not linked, and a settings.local.json or .mcp.json that"
  echo "  would change is moved to <name>.backup.<timestamp>. Run it from your project,"
  echo "  not from this repo."
  echo ""
  echo "  Note: .claude/settings.json is NOT symlinked — your global ~/.claude/settings.json"
  echo "  already provides plugins + hooks. A committed .claude/settings.json + .claude/hooks/"
  echo "  (Claude-on-web bootstrap) come from the --tooling payload below."
  echo ""
  echo "With --tooling, additionally COPIES into the project root (idempotent, never clobbers):"
  echo "  Makefile, scripts/, .githooks/, .github/workflows/, .editorconfig, .markdownlint-cli2.jsonc,"
  echo "  .claude/hooks/session-start.sh, .claude/settings.json (Claude-on-web bootstrap)"
  echo "  (run scripts/install-tooling.sh directly for the tooling layer on its own)"
  echo "  --tooling applies to a setup run or --dry-run; it is ignored with --check/--list/--status."
  echo "  A project declines individual payload files via .tooling-ignore at its root."
  echo "  --tooling only COPIES the git hooks; add --git-hooks to activate them."
}

# Handle --help flag
if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
  show_help
  exit 0
fi

# Handle --list flag
if [ "$1" = "--list" ] || [ "$1" = "-l" ]; then
  echo "Available templates:"
  echo ""
  echo "  all       (all templates below)"
  for template in "$TEMPLATES_PATH"/*.json; do
    name=$(basename "$template" .json)
    echo "  $name"
  done
  echo ""
  echo "Usage: $0 <template> [template2] ..."
  echo "Note: 'base' is always included automatically"
  exit 0
fi

# Every mode below reports or changes the symlinks, so settle which ones apply.
if [ $# -gt 0 ]; then
  resolve_links
fi

# Handle --status flag
if [ "$1" = "--status" ] || [ "$1" = "-s" ]; then
  echo "Claude Code Configuration Status"
  echo "================================="
  echo ""
  echo "Current directory: $(pwd)"
  echo ""
  note_unknown_plugin

  if [ ! -d .claude ]; then
    echo "Status: Not configured (no .claude/ directory)"
    exit 0
  fi

  echo ".claude/ directory exists"
  echo ""

  # Check directory symlinks
  for item in "${LINK_ITEMS[@]}"; do
    if [ -L .claude/$item ]; then
      target=$(readlink .claude/$item)
      if [ -d .claude/$item ]; then
        echo "✓ $item -> $target"
      else
        echo "✗ $item -> $target (broken symlink)"
      fi
    else
      echo "✗ $item (missing)"
    fi
  done
  for item in "${OWN_ITEMS[@]}"; do
    echo "- $item is the project's own directory (not linked)"
  done
  for item in "${PLUGIN_ITEMS[@]}"; do
    if is_setup_link "$item"; then
      echo "? $item symlink is left over: the plugin provides it (re-run setup to remove it)"
    else
      echo "- $item provided by the claude-code-config plugin (not linked)"
    fi
  done

  # Check settings file
  echo ""
  if [ -f .claude/settings.local.json ]; then
    echo "✓ settings.local.json exists"
    # Try to extract _generated_from
    if command -v python3 &> /dev/null; then
      generated_from=$(python3 -c "import json; d=json.load(open('.claude/settings.local.json')); print(' + '.join(d.get('_generated_from', ['unknown'])))" 2> /dev/null || echo "unknown")
      echo "  Generated from: $generated_from"
    fi
  else
    echo "✗ settings.local.json (missing)"
  fi

  echo ""
  if [ -f .mcp.json ]; then
    echo "✓ .mcp.json exists"
    if command -v python3 &> /dev/null; then
      server_count=$(python3 -c "import json; d=json.load(open('.mcp.json')); print(len(d.get('mcpServers', {})))" 2> /dev/null || echo "unknown")
      echo "  MCP servers configured: $server_count"
    fi
  else
    echo "- .mcp.json (not configured)"
  fi

  exit 0
fi

# Handle --dry-run flag
if [ "$1" = "--dry-run" ] || [ "$1" = "-n" ]; then
  shift
  DRY_RUN=true
  if [ $# -eq 0 ]; then
    echo "Usage: $0 --dry-run <project-type> [additional-types...]"
    echo "Preview what would be created without making changes."
    exit 1
  fi
fi

# Handle --check flag
if [ "$1" = "--check" ] || [ "$1" = "-c" ]; then
  shift
  if [ $# -eq 0 ]; then
    echo "Usage: $0 --check <project-type> [additional-types...]"
    echo "Check if project settings have drifted from canonical templates."
    exit 1
  fi

  HAS_ISSUES=false

  echo "Checking Claude Code configuration..."
  echo ""
  note_unknown_plugin

  # Check symlinks
  for item in "${LINK_ITEMS[@]}"; do
    if [ -L .claude/$item ]; then
      target=$(readlink .claude/$item)
      if [ -d .claude/$item ]; then
        echo "✓ $item symlink OK -> $target"
      else
        echo "✗ $item symlink BROKEN -> $target"
        HAS_ISSUES=true
      fi
    elif [ ! -e .claude/$item ]; then
      echo "✗ $item missing"
      HAS_ISSUES=true
    fi
  done
  for item in "${OWN_ITEMS[@]}"; do
    echo "- $item is the project's own directory (not linked)"
  done
  for item in "${PLUGIN_ITEMS[@]}"; do
    if is_setup_link "$item"; then
      echo "✗ $item symlink is left over: the plugin provides it"
      HAS_ISSUES=true
    else
      echo "- $item provided by the claude-code-config plugin (not linked)"
    fi
  done

  echo ""

  # Check settings
  if [ ! -f .claude/settings.local.json ]; then
    echo "✗ No .claude/settings.local.json found"
    echo ""
    echo "Run '$0 $*' to create configuration."
    exit 1
  fi

  check_python

  EXPECTED=$(python3 "$SCRIPT_DIR/merge-settings.py" "$TEMPLATES_PATH" base "$@")
  CURRENT=$(cat .claude/settings.local.json)

  if [ "$EXPECTED" = "$CURRENT" ]; then
    echo "✓ Settings match templates (base $*)"
  else
    echo "✗ Settings have drifted from templates"
    HAS_ISSUES=true
  fi

  # Check .mcp.json if mcp-templates exist
  if [ -d "$MCP_TEMPLATES_PATH" ]; then
    echo ""
    if [ -f .mcp.json ]; then
      # Unfiltered, merge-mcp.py fails on a type with no MCP template and
      # `set -e` kills check mode with a bare exit 1 before any verdict prints.
      mcp_types_for "$@"
      if MCP_EXPECTED=$(python3 "$SCRIPT_DIR/merge-mcp.py" "$MCP_TEMPLATES_PATH" "${MCP_TYPES[@]}" 2> /dev/null); then
        MCP_CURRENT=$(cat .mcp.json)
        if [ "$MCP_EXPECTED" = "$MCP_CURRENT" ]; then
          echo "✓ .mcp.json matches MCP templates (${MCP_TYPES[*]})"
        else
          echo "✗ .mcp.json has drifted from MCP templates"
          HAS_ISSUES=true
        fi
      else
        echo "✗ merge-mcp.py failed computing expected .mcp.json (${MCP_TYPES[*]})"
        HAS_ISSUES=true
      fi
    else
      echo "- .mcp.json not found (optional)"
    fi
  fi

  echo ""
  if [ "$HAS_ISSUES" = true ]; then
    echo "Issues found. To fix, run:"
    echo "  $0 $*"
    exit 1
  else
    echo "All checks passed!"
    exit 0
  fi
fi

# Show help if no arguments
if [ $# -eq 0 ]; then
  show_help
  exit 1
fi

# Collect all requested types
TYPES=("$@")

# Expand "all" to all available templates (excluding base, which is always included)
if [ "${TYPES[0]}" = "all" ]; then
  TYPES=()
  for template in "$TEMPLATES_PATH"/*.json; do
    name=$(basename "$template" .json)
    if [ "$name" != "base" ]; then
      TYPES+=("$name")
    fi
  done
  echo "Using all templates: ${TYPES[*]}"
  echo ""
fi

# Validate all types exist
for type in "${TYPES[@]}"; do
  if [ "$type" != "base" ] && [ ! -f "$TEMPLATES_PATH/$type.json" ]; then
    echo "Error: Unknown template '$type'"
    echo "Run '$0 --list' to see available templates"
    exit 1
  fi
done

# Validate repo structure
for item in agents skills rules; do
  if [ ! -d "$REPO_ROOT/$item" ]; then
    echo "Error: $REPO_ROOT/$item does not exist"
    echo "The repository structure appears incomplete."
    exit 1
  fi
  if [ -L "$REPO_ROOT/$item" ]; then
    echo "Error: $REPO_ROOT/$item is a symlink, not a real directory"
    echo "Run this script from the actual repository, not a symlinked location."
    exit 1
  fi
done

# Check Python early for dry-run preview
check_python

# Handle dry-run preview
if [ "$DRY_RUN" = true ]; then
  echo "Dry-run: Preview of changes (nothing will be modified)"
  echo "========================================================="
  echo ""
  echo "Directory: $(pwd)"
  echo ""
  note_unknown_plugin
  echo "Would create:"
  echo "  .claude/"
  for item in "${LINK_ITEMS[@]}"; do
    printf '  ├── %-20s-> %s\n' "$item" "$REPO_ROOT/$item"
  done
  echo "  ├── settings.local.json"
  echo "  └── .mcp.json (project root)"
  if [ ${#OWN_ITEMS[@]} -gt 0 ]; then
    echo ""
    echo "  Left in place: ${OWN_ITEMS[*]} (the project's own, so not linked)"
  fi
  if [ ${#PLUGIN_ITEMS[@]} -gt 0 ]; then
    echo ""
    echo "  Not linked: ${PLUGIN_ITEMS[*]} (the claude-code-config plugin provides them)"
  fi
  if in_own_repo; then
    echo ""
    echo "  Note: this is the claude-code-config repo itself, so a real run is refused here."
  fi
  echo ""
  echo "Generated settings.local.json content:"
  echo "---------------------------------------"
  python3 "$SCRIPT_DIR/merge-settings.py" "$TEMPLATES_PATH" base "${TYPES[@]}"
  echo ""
  if [ -d "$MCP_TEMPLATES_PATH" ]; then
    mcp_types_for "${TYPES[@]}"
    if [ "$HAS_MCP" = true ]; then
      echo "Generated .mcp.json content:"
      echo "----------------------------"
      python3 "$SCRIPT_DIR/merge-mcp.py" "$MCP_TEMPLATES_PATH" "${MCP_TYPES[@]}"
      echo ""
    else
      echo "  (no MCP templates found for ${TYPES[*]}, no .mcp.json would be generated)"
      echo ""
    fi
  fi
  if [ "$INSTALL_TOOLING" = true ]; then
    echo "Project tooling (--tooling) — would copy into $(pwd):"
    "$SCRIPT_DIR/install-tooling.sh" --dry-run "${TYPES[@]}"
    echo ""
  fi
  echo "To apply these changes, run without --dry-run:"
  echo "  $0 ${TYPES[*]}"
  exit 0
fi

# Warn if Claude Code CLI is not installed (non-blocking)
if ! command -v claude &> /dev/null; then
  echo "Note: Claude Code CLI not found in PATH"
  echo "Install from: https://claude.ai/code"
  echo ""
fi

# This repo's own .claude/skills is a tracked directory of project skills, not
# a link to replace, and its settings.local.json is a deliberate selection.
if in_own_repo; then
  echo "Error: this is the claude-code-config repo itself, not a project:"
  echo "  $(pwd)"
  echo ""
  echo "Run this script from your project's root directory instead."
  echo "To regenerate this repo's own permissions, run from its root:"
  echo "  python3 scripts/merge-settings.py settings-templates base <types> > .claude/settings.local.json"
  exit 1
fi

note_unknown_plugin

# Create .claude directory in current project
# Handle existing .claude (file, broken symlink, or symlink to non-directory)
if [ -L .claude ]; then
  # Remove any existing symlink (broken or otherwise)
  rm .claude
elif [ -e .claude ] && [ ! -d .claude ]; then
  echo "Error: .claude exists but is not a directory"
  echo "Please remove it first: rm .claude"
  exit 1
fi
# Use /bin/mkdir to avoid shell aliases that may not support -p
/bin/mkdir -p .claude || {
  echo "Error: Failed to create .claude directory"
  exit 1
}

# Legacy cleanup: the repo's former commands/ layout was merged into skills/,
# so remove a stale .claude/commands SYMLINK from older installs. Symlinks
# only — a real .claude/commands directory (the project's own slash commands,
# unrelated to this repo) must never be deleted.
if [ -L .claude/commands ]; then
  rm .claude/commands
fi

# Symlink the shared resources. A symlink already there is ours to replace, and
# resolve_links has taken out the project's own directories. That leaves a stray
# file, which is moved aside, never deleted.
for item in "${LINK_ITEMS[@]}"; do
  if [ -L .claude/$item ]; then
    rm .claude/$item
  elif [ -e .claude/$item ]; then
    backup=.claude/$item.backup.$(date +%s)
    echo "Backing up existing file: .claude/$item -> $backup"
    mv .claude/$item "$backup"
  fi
  ln -s "$REPO_ROOT/$item" .claude/$item
done

# The plugin already provides these. Drop the link an earlier run made; a
# directory or link of the project's own is not ours to touch.
for item in "${PLUGIN_ITEMS[@]}"; do
  if is_setup_link "$item"; then
    echo "Removing .claude/$item symlink: the claude-code-config plugin provides it"
    rm .claude/$item
  fi
done

# NOTE: .claude/settings.json is intentionally NOT symlinked. The global
# ~/.claude/settings.json (also -> this repo) already provides plugins + hooks,
# so a per-project symlink is redundant — and it would clobber a committed
# .claude/settings.json (the Claude-on-web bootstrap installed via --tooling).

echo "Generating settings.local.json (base + ${TYPES[*]})..."
generate_file .claude/settings.local.json \
  python3 "$SCRIPT_DIR/merge-settings.py" "$TEMPLATES_PATH" base "${TYPES[@]}"

# Generate .mcp.json if mcp-templates directory exists
if [ -d "$MCP_TEMPLATES_PATH" ]; then
  echo "Generating .mcp.json (base + ${TYPES[*]})..."
  # Only generate if at least one requested type has an MCP template
  mcp_types_for "${TYPES[@]}"
  if [ "$HAS_MCP" = true ]; then
    generate_file .mcp.json \
      python3 "$SCRIPT_DIR/merge-mcp.py" "$MCP_TEMPLATES_PATH" "${MCP_TYPES[@]}"
  else
    echo "  (no MCP templates found for ${TYPES[*]}, skipping .mcp.json)"
  fi
fi

echo ""
echo "Project Claude Code config created!"
echo ""
for item in "${LINK_ITEMS[@]}"; do
  printf '  .claude/%-20s-> %s\n' "$item" "$REPO_ROOT/$item"
done
if [ ${#OWN_ITEMS[@]} -gt 0 ]; then
  echo "  (${OWN_ITEMS[*]} left in place: the project's own, so not linked)"
fi
if [ ${#PLUGIN_ITEMS[@]} -gt 0 ]; then
  echo "  (${PLUGIN_ITEMS[*]} not linked: the claude-code-config plugin provides them)"
fi
echo "  .claude/settings.local.json (base + ${TYPES[*]})"
if [ -f .mcp.json ]; then
  echo "  .mcp.json                   (MCP server config)"
fi
echo ""
echo "Verify: ls -la .claude/"

# Vendor the hard-tooling layer (Makefile + scripts + CI + git hooks) if requested.
if [ "$INSTALL_TOOLING" = true ]; then
  echo ""
  echo "Installing project tooling (--tooling)..."
  # shellcheck disable=SC2046 # deliberate word-split: empty unless --git-hooks
  "$SCRIPT_DIR/install-tooling.sh" $(_tooling_hook_flag) "${TYPES[@]}"
fi
