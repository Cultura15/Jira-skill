#!/usr/bin/env bash
# One build or test at a time: all Claude sessions share this checkout.
# Usage: lock.sh acquire <name> | wait <name> | rename <old> <new> | release <name> | status
# Exit: 0 ok, 1 held by another ticket or session, 2 held for over 4 h (its session probably died).
set -euo pipefail

lock="$(git rev-parse --path-format=absolute --git-common-dir)/claude-build.lock"
stale_after=14400
name="${2:-}"
session="${CLAUDE_CODE_SESSION_ID:-}"

holder() { cut -d' ' -f1 "$lock" 2>/dev/null || true; }
started() { cut -d' ' -f2 "$lock" 2>/dev/null || true; }
holder_session() { cut -d' ' -f3 "$lock" 2>/dev/null || true; }

acquire() {
  # noclobber makes "create only if missing" a single step, so two sessions can't both win.
  if (set -o noclobber; echo "$name $(date +%s) $session" > "$lock") 2>/dev/null; then echo "locked by $name"; return 0; fi
  local since; since=$(started)
  if [[ "$since" =~ ^[0-9]+$ ]] && (( $(date +%s) - since > stale_after )); then
    echo "stale: $(holder) has held the lock for over 4 h" >&2; return 2
  fi
  echo "busy: $(holder)" >&2; return 1
}

need_name() { [[ "$1" =~ ^[A-Za-z0-9-]+$ ]] || { echo "lock.sh: give a ticket key" >&2; exit 64; }; }

# Two sessions can use the same name, so the session id decides. The owner's terminal has no id: the name is enough there.
need_mine() {
  [[ "$(holder)" == "$name" ]] || { echo "not yours: held by $(holder)" >&2; exit 1; }
  local other; other=$(holder_session)
  if [[ -n "$session" && -n "$other" && "$session" != "$other" ]]; then
    echo "not yours: $name is held by another session" >&2; exit 1
  fi
}

case "${1:-}" in
  acquire) need_name "$name"; acquire ;;
  wait)
    need_name "$name"
    while :; do
      code=0; acquire 2>/dev/null || code=$?
      [[ $code -eq 1 ]] || break
      sleep "${LOCK_POLL_SECONDS:-30}"
    done
    [[ $code -eq 0 ]] || acquire ;;
  rename)
    need_name "$name"; need_name "${3:-}"
    [[ -f "$lock" ]] || { echo "not locked" >&2; exit 1; }
    need_mine
    echo "$3 $(started) $(holder_session)" > "$lock.new"
    mv "$lock.new" "$lock"; echo "locked by $3" ;;
  release)
    need_name "$name"
    [[ -f "$lock" ]] || { echo "not locked"; exit 0; }
    need_mine
    rm "$lock"; echo "released" ;;
  status) if [[ -f "$lock" ]]; then echo "$(holder) for $(( ($(date +%s) - $(started)) / 60 )) min"; else echo "free"; fi ;;
  *) echo "usage: lock.sh acquire <name> | wait <name> | rename <old> <new> | release <name> | status" >&2; exit 64 ;;
esac
