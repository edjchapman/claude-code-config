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
# `ruff format` runs only in a repo that runs it itself, and `ruff check --fix`
# only in a repo that configures ruff. A repo that never adopted them gets
# rewrapped lines or default-rule fixes (unused imports removed) it didn't ask
# for, and that diff can break its own gates (a line-count ratchet, a
# no-unrelated-changes review). A file outside any git repo has no convention
# to break, so it is still formatted and linted.

set -u

# Prints the root of the git repo that owns <file>, or fails outside any repo.
# The file decides the repo, not the session's working directory, which may be
# another repo entirely.
file_repo_root() {
  local dir
  dir=$(cd "$(dirname "$1")" 2> /dev/null && pwd -P) || return 1
  git -C "$dir" rev-parse --show-toplevel 2> /dev/null
}

# True when the repo at <root> runs `ruff <mode>` (format or check) on <file>:
# ruff config for that mode on the way from the file up to <root>, or a
# pre-commit hook, Makefile, justfile or CI workflow that calls it. Always true
# with an empty <root>, a file outside any repo. Matches text rather than
# parsing TOML or YAML, so a commented-out line still opts a repo in.
ruff_runs() {
  local mode=$1 file=$2 root=$3 dir
  [ -n "$root" ] || return 0
  dir=$(cd "$(dirname "$file")" && pwd -P)
  while :; do
    case $mode in
      format) grep -Eqs '^\[(tool\.ruff\.)?format\]' "$dir/pyproject.toml" "$dir/ruff.toml" "$dir/.ruff.toml" && return 0 ;;
      check) { [ -f "$dir/ruff.toml" ] || [ -f "$dir/.ruff.toml" ] || grep -Eqs '^\[tool\.ruff[].]' "$dir/pyproject.toml"; } && return 0 ;;
    esac
    [ "$dir" = "$root" ] || [ "$dir" = / ] && break
    dir=$(dirname "$dir")
  done
  grep -Eqs "ruff[- ]$mode" "$root/.pre-commit-config.yaml" "$root/Makefile" "$root/justfile" && return 0
  grep -Eqrs "ruff[- ]$mode" "$root/.github/workflows" && return 0
  # ruff-pre-commit's lint hook id is plain `ruff` (`ruff-check` is newer).
  [ "$mode" = check ] && grep -Eqs '^[[:space:]-]*id:[[:space:]]*["'\'']?ruff["'\'']?[[:space:]]*(#.*)?$' "$root/.pre-commit-config.yaml" && return 0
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

ROOT=$(file_repo_root "$FILE_PATH")

case "$FILE_PATH" in
  *.py)
    # Find ruff: global first, then the edited file's repo's venv
    if command -v ruff &> /dev/null; then
      RUFF="ruff"
    elif [ -n "$ROOT" ] && [ -f "$ROOT/.venv/bin/ruff" ]; then
      RUFF="$ROOT/.venv/bin/ruff"
    else
      exit 0
    fi
    ruff_runs format "$FILE_PATH" "$ROOT" && "$RUFF" format --quiet "$FILE_PATH" 2> /dev/null
    ruff_runs check "$FILE_PATH" "$ROOT" && "$RUFF" check --fix --quiet "$FILE_PATH" 2> /dev/null
    ;;
  *.js | *.jsx | *.ts | *.tsx | *.css | *.scss | *.json | *.md)
    # Find prettier: the edited file's repo's node_modules first, then global
    if [ -n "$ROOT" ] && [ -f "$ROOT/node_modules/.bin/prettier" ]; then
      PRETTIER="$ROOT/node_modules/.bin/prettier"
    elif command -v prettier &> /dev/null; then
      PRETTIER="prettier"
    else
      exit 0
    fi
    "$PRETTIER" --write --log-level silent "$FILE_PATH" 2> /dev/null
    ;;
  *)
    exit 0
    ;;
esac

exit 0
