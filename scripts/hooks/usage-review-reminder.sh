#!/usr/bin/env bash
# Remind the owner of an opted-in repo when a usage review is due
#
# Why: a usage review only improves a config if someone runs it, and nothing
# else prompts for one. In a repo that commits `.claude/usage-review` this
# prints one line at session start when the newest report under
# ~/.claude/usage-review/ is more than 30 days old, or there is none. Everywhere
# else it exits at once. It costs one marker check and one directory listing:
# no network, and no transcript is read. Warn-only: it never runs the review.
# The line goes into the session's context, as every SessionStart hook's
# output does, so it is Claude that passes the reminder on.

set -u

DUE_AFTER_DAYS=30

command -v git > /dev/null 2>&1 || exit 0

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/hook-input.sh
. "$SCRIPT_DIR/lib/hook-input.sh"

PAYLOAD=$(cat 2> /dev/null || true)
CWD=$(hook_field "$PAYLOAD" cwd)
[ -n "$CWD" ] || CWD=$PWD

# Committed, not merely present: the review reads the marker from HEAD too,
# so an uncommitted file must not start reminders for a mode that is off.
# A file, not a directory: a dotfiles repo that tracks ~/.claude has a
# directory of reports at this path and has not opted in.
[ "$(git -C "$CWD" cat-file -t HEAD:.claude/usage-review 2> /dev/null)" = blob ] || exit 0

[ -n "${HOME:-}" ] || exit 0
today=$(date +%F)

# Reports are named for the day they were written, so the newest is the last
# name the glob yields and no file needs opening.
newest=""
for report in "$HOME"/.claude/usage-review/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].md; do
  [ -f "$report" ] || continue
  day=${report##*/}
  day=${day%.md}
  # A name from the future is not a report, and would silence the reminder for good.
  [[ "$day" > "$today" ]] && continue
  newest=$day
done

if [ -z "$newest" ]; then
  echo "usage-review: no usage review has been run on this machine yet. Run /ccc-usage-review when you have a moment."
  exit 0
fi

# BSD date first (macOS), then GNU.
cutoff=$(date -v-"$DUE_AFTER_DAYS"d +%F 2> /dev/null || date -d "$DUE_AFTER_DAYS days ago" +%F 2> /dev/null) || exit 0
if [[ "$newest" < "$cutoff" ]]; then
  echo "usage-review: the last usage review was on $newest, more than $DUE_AFTER_DAYS days ago. Run /ccc-usage-review when you have a moment."
fi
exit 0
