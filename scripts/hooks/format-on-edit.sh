#!/usr/bin/env bash
# Auto-format files after Claude edits them (unified Python + JS/TS formatter)
#
# Why: deliberately NOT `async` — the formatter rewrites files in place, so
# running it in the background could race a subsequent Edit of the same file in
# the same turn.
#
# The harness passes the hook payload as JSON on stdin; the edited file path is
# at .tool_input.file_path. (The older $CLAUDE_FILE_PATH env var is NOT set by
# the harness — relying on it made this hook a silent no-op.) A positional arg
# is still honoured as a fallback for manual runs and tests.
# Only runs if the relevant formatter is available.
#
# `ruff format` runs only in a repo that runs it itself. A repo that never
# adopted it gets reformatted lines it didn't ask for, and that diff can break
# its own gates (a line-count ratchet, a no-unrelated-changes review). A file
# outside any git repo has no convention to break, so it is still formatted.

set -u

# True when the repo owning <file> runs ruff format: a ruff format config on the
# way from the file up to the repo root, or a pre-commit hook, Makefile,
# justfile or CI workflow that calls it. The file decides the repo, not the
# session's working directory, which may be another repo entirely.
uses_ruff_format() {
  local dir root
  dir=$(cd "$(dirname "$1")" 2> /dev/null && pwd -P) || return 1
  root=$(git -C "$dir" rev-parse --show-toplevel 2> /dev/null) || return 0
  while :; do
    grep -Eqs '^\[(tool\.ruff\.)?format\]' "$dir/pyproject.toml" "$dir/ruff.toml" "$dir/.ruff.toml" && return 0
    [ "$dir" = "$root" ] || [ "$dir" = / ] && break
    dir=$(dirname "$dir")
  done
  grep -Eqs 'ruff[- ]format' "$root/.pre-commit-config.yaml" "$root/Makefile" "$root/justfile" && return 0
  grep -Eqrs 'ruff[- ]format' "$root/.github/workflows" && return 0
  return 1
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/hook-input.sh
. "$SCRIPT_DIR/lib/hook-input.sh"

PAYLOAD=$(cat 2> /dev/null || true)
FILE_PATH=$(hook_field "$PAYLOAD" tool_input.file_path)
# Fallbacks: legacy env var, then positional arg (manual runs / tests).
FILE_PATH="${FILE_PATH:-${CLAUDE_FILE_PATH:-${1:-}}}"

# Only run if file exists
[ -f "$FILE_PATH" ] || exit 0

case "$FILE_PATH" in
  *.py)
    # Find ruff: check global first, then project-local venv
    if command -v ruff &> /dev/null; then
      RUFF="ruff"
    else
      GIT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
      if [ -n "$GIT_ROOT" ] && [ -f "$GIT_ROOT/.venv/bin/ruff" ]; then
        RUFF="$GIT_ROOT/.venv/bin/ruff"
      else
        exit 0
      fi
    fi
    uses_ruff_format "$FILE_PATH" && $RUFF format --quiet "$FILE_PATH" 2> /dev/null
    $RUFF check --fix --quiet "$FILE_PATH" 2> /dev/null
    ;;
  *.js | *.jsx | *.ts | *.tsx | *.css | *.scss | *.json | *.md)
    # Find prettier: check project-local (resolved to git root) first, then global
    GIT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
    if [ -n "$GIT_ROOT" ] && [ -f "$GIT_ROOT/node_modules/.bin/prettier" ]; then
      PRETTIER="$GIT_ROOT/node_modules/.bin/prettier"
    elif command -v prettier &> /dev/null; then
      PRETTIER="prettier"
    else
      exit 0
    fi
    $PRETTIER --write --log-level silent "$FILE_PATH" 2> /dev/null
    ;;
  *)
    exit 0
    ;;
esac

exit 0
