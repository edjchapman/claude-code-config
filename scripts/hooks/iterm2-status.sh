#!/usr/bin/env bash
# Forward session events to iTerm2's Claude Code status integration.
#
# Why: iTerm2 ships a helper that renders live session state in the terminal's
# status bar (`it2 handle-agent-hook`, and `cc-status` before it). Wiring it
# through the repo's own hook definitions (ADR-0001) gives every machine that
# has the helper its status display, whether or not iTerm2's installer ran.
# Where the installer did run, it registers the helper in the user settings
# file itself and writes it back after a sync removes it (#270): the sync
# leaves that registration alone (ADR-0002), and this script stands down
# wherever it is present, because the registration already reports every event.
#
# The helpers are machine-specific — they live inside iTerm.app, and this repo
# is installed as a plugin on machines that have no iTerm2 — so their absence
# is the normal case, not an error. This script exits 0 either way and never
# blocks a tool call, which matters because it is wired on PreToolUse.
#
# Both helpers report the same status, so exactly one must run per event:
# the newer one when it works, the older one otherwise. "Otherwise" includes
# an `it2` that exists but fails, because an `it2` too old to know the
# subcommand cannot be told apart from one that has it without running it.

set -u

NEWER="${HOME}/.config/iterm2/it2"
OLDER="${HOME}/.config/iterm2/cc-status"
[ -x "$NEWER" ] || [ -x "$OLDER" ] || exit 0

# Matched as text, not parsed: this runs on every tool call. iTerm2 escapes
# both the quotes and the slashes (`\"\/Users\/…\/it2\"`); a sync rewrites the
# file with the slashes bare. Either spelling has to match.
SETTINGS="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json"
if grep -Eqs '\\?/\.config\\?/iterm2\\?/it2(\\")? handle-agent-hook' "$SETTINGS"; then
  exit 0
fi

# Read once: a helper consumes stdin, and the fallback needs the payload too.
payload=$(cat)

if [ -x "$NEWER" ] && printf '%s' "$payload" | "$NEWER" handle-agent-hook; then
  exit 0
fi

# A helper's exit code must never reach the harness: non-zero on PreToolUse
# would block the tool call.
if [ -x "$OLDER" ]; then
  printf '%s' "$payload" | "$OLDER" || true
fi
exit 0
